"""Offline Lean 4 adapter. No shell, Lake build scripts, or toolchain downloads."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from research import Invalid, nonblank, require, shape


TOOLCHAIN = re.compile(r"leanprover/lean4:v(4\.\d+\.\d+)")
DECL = re.compile(r"[A-Za-z_][A-Za-z0-9_']*(?:\.[A-Za-z_][A-Za-z0-9_']*)+")
MODULE = re.compile(r"[A-Z][A-Za-z0-9_]*(?:\.[A-Z][A-Za-z0-9_]*)*")
STDLIB_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def validate(registry, cid, plan):
    require(registry.lookup(cid)["kind"] == "formal", f"{cid}: lean4 is for a formal claim")
    shape(plan, "profile proof toolchain declaration expected_type coverage approved_axioms dependencies", cid)
    require(isinstance(plan["declaration"], str) and DECL.fullmatch(plan["declaration"]),
            f"{cid}: use an explicit qualified Lean declaration")
    require(plan["coverage"] in ("whole-theorem", "supporting-lemma"), f"{cid}: invalid formal coverage")
    nonblank(plan["expected_type"], "Lean expected_type")
    require(plan["expected_type"].splitlines() == [plan["expected_type"]] and
            not any(token in plan["expected_type"] for token in ("#", "--", "/-", "-/")),
            "Lean expected_type must be one expression on one line")
    axioms = plan["approved_axioms"]
    require(isinstance(axioms, list) and all(isinstance(x, str) for x in axioms)
            and len(axioms) == len(set(axioms)) and set(axioms) <= STDLIB_AXIOMS,
            "approved_axioms must be a subset of propext, Classical.choice, Quot.sound; never sorryAx")
    proof = registry.artifact(cid, plan["proof"])
    pin = registry.artifact(cid, plan["toolchain"])
    require(proof.path == "VibeProof.lean" and pin.path == "lean-toolchain",
            "pin VibeProof.lean and lean-toolchain as artifacts")
    require(TOOLCHAIN.fullmatch(pin.data.decode("ascii").strip()), "pin an exact Lean 4 release")
    dependencies = plan["dependencies"]
    require(isinstance(dependencies, dict), "Lean dependencies must map modules to locked artifacts")
    keys = {plan["proof"], plan["toolchain"]}
    for name, data in dependencies.items():
        require(MODULE.fullmatch(name) and name.split(".")[0] not in {"VibeProof", "Init", "Lean", "Std"},
                f"invalid external Lean module: {name}")
        shape(data, "artifact revision", f"Lean dependency {name}")
        require(isinstance(data["revision"], str) and re.fullmatch(r"[0-9a-f]{40}", data["revision"]),
                f"Lean dependency {name} needs a pinned source commit")
        compiled = registry.artifact(cid, data["artifact"])
        require(compiled.path == "lean-deps/" + name.replace(".", "/") + ".olean",
                f"wrong pinned .olean path for {name}")
        keys.add(data["artifact"])
    return keys


def invoke(binary, args, work, env):
    try:
        result = subprocess.run([binary, *args], cwd=work, env=env, stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, encoding="utf-8", timeout=90, check=False)
    except subprocess.TimeoutExpired as exc:
        raise Invalid("Lean audit timed out after 90 seconds") from exc
    require(result.returncode == 0, f"Lean {' '.join(args)} failed:\n{(result.stdout + result.stderr)[-2400:]}")
    return result.stdout + result.stderr


def run(registry, cid, plan, executable=None):
    command = executable or shutil.which("lean")
    require(command, "Lean is unavailable. Provide --lean-bin pointing to the pinned, installed Lean binary")
    # An explicit real binary avoids an elan shim downloading a missing toolchain.
    binary = str(Path(command).absolute())
    require(Path(binary).is_file() and os.access(binary, os.X_OK), "Lean binary is not executable")
    require(not Path(binary).is_symlink() or Path(binary).resolve().name != "elan",
            "use the pinned Lean installation binary, not an elan shim")
    pin = TOOLCHAIN.fullmatch(registry.artifact(cid, plan["toolchain"]).data.decode("ascii").strip())[1]
    decl = plan["declaration"]
    with tempfile.TemporaryDirectory(prefix="vibe-lean-") as tmp:
        work = Path(tmp)
        env = {"LANG": "C", "LC_ALL": "C", "HOME": tmp, "LEAN_PATH": tmp}
        version = invoke(binary, ["--version"], work, env)
        actual = re.search(r"\bversion (4\.\d+\.\d+)(?=[,\s])", version)
        require(actual and actual[1] == pin, f"expected Lean {pin}, got {version.strip()}")
        (work / "VibeProof.lean").write_bytes(registry.artifact(cid, plan["proof"]).data)
        for name, dependency in plan["dependencies"].items():
            dest = work / (name.replace(".", "/") + ".olean")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(registry.artifact(cid, dependency["artifact"]).data)
        invoke(binary, ["-o", "VibeProof.olean", "VibeProof.lean"], work, env)
        (work / "VibeAudit.lean").write_text(
            f"""import Lean
import VibeProof
open Lean Elab Command Meta
set_option autoImplicit false
def vibeExpectedContract : Prop := ({plan['expected_type']})
run_cmd
  liftTermElabM do
    let actual ← getConstInfo `{decl}
    let expected ← getConstInfo `vibeExpectedContract
    let .thmInfo _ := actual | throwError "expected a theorem declaration"
    let .defnInfo wanted := expected | throwError "expected proposition missing"
    unless actual.levelParams.length == wanted.levelParams.length do
      throwError "declaration has a different universe signature"
    let proposition := wanted.value.instantiateLevelParams wanted.levelParams (actual.levelParams.map Level.param)
    unless ← isDefEq actual.type proposition do
      throwError m!"theorem type mismatch: expected {{proposition}}, got {{actual.type}}"
#print axioms {decl}
""",
            encoding="utf-8",
        )
        output = invoke(binary, ["VibeAudit.lean"], work, env)
    plain = re.findall(r"^'" + re.escape(decl) + r"' does not depend on any axioms\s*$", output, re.M)
    listed = re.findall(r"^'" + re.escape(decl) + r"' depends on axioms: \[([^\]]*)\]\s*$", output, re.M)
    require(len(plain) + len(listed) == 1, f"could not read a unique Lean axiom audit for {decl}: {output[-1200:]}")
    used = sorted(x.strip() for x in listed[0].split(",") if x.strip()) if listed else []
    bad = sorted(set(used) - set(plan["approved_axioms"]))
    require(not bad, f"Lean rejected unapproved axioms: {', '.join(bad)}")
    return {"coverage": plan["coverage"], "declaration": decl, "checked_type": plan["expected_type"],
            "toolchain": f"leanprover/lean4:v{pin}", "axioms": used,
            "approved_axioms": sorted(plan["approved_axioms"]),
            "dependency_revisions": {key: value["revision"] for key, value in plan["dependencies"].items()}}
