import hashlib
import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class QuantumTests(unittest.TestCase):
    def test_norm_and_determinism(self):
        from quantum_unit import QuantumResistantComputeUnit
        a = QuantumResistantComputeUnit("p1")
        b = QuantumResistantComputeUnit("p1")
        ha = a.process_quantum_message("m", 1, [0.7071, 0, 0, 0.7071])
        hb = b.process_quantum_message("m", 1, [0.7071, 0, 0, 0.7071])
        self.assertEqual(ha, hb)
        self.assertEqual(len(ha), 64)
        vec = a.evaluator.state_vector
        self.assertAlmostEqual(math.sqrt(sum(x * x for x in vec)), 1.0, places=9)
        self.assertEqual(a.get_snapshot()["latest_state_hash"], ha)

    def test_invalid_dim_and_payload_fail_closed(self):
        from quantum_unit import QuantumStateEvaluator
        with self.assertRaises(ValueError):
            QuantumStateEvaluator(dim=0)
        with self.assertRaises(ValueError):
            QuantumStateEvaluator().apply_unitary_projection([float("nan")])


class HopfTests(unittest.TestCase):
    def test_small_deterministic_bounded(self):
        hopf = load("hopf", "scripts/hopf_engine_pure.py")
        r1 = hopf.evaluate_hopf_holonomy_pure(num_trajectories=8, steps=10)
        r2 = hopf.evaluate_hopf_holonomy_pure(num_trajectories=8, steps=10)
        self.assertEqual(r1, r2)
        self.assertGreaterEqual(r1["mean_s2_z"], -1.0)
        self.assertLessEqual(r1["mean_s2_z"], 1.0)

    def test_invalid_args_fail_closed(self):
        hopf = load("hopf2", "scripts/hopf_engine_pure.py")
        with self.assertRaises(ValueError):
            hopf.evaluate_hopf_holonomy_pure(num_trajectories=0, steps=10)
        with self.assertRaises(ValueError):
            hopf.evaluate_hopf_holonomy_pure(num_trajectories=8, steps=0)


class CascadeTests(unittest.TestCase):
    def test_hash_only_no_transfer(self):
        cascade = load("cascade", "scripts/cascade_executor.py")
        result = cascade.execute_sweep()
        expected = hashlib.sha256(json.dumps(
            {"project": "the_swerv_note", "total_btc": 75.0}, sort_keys=True
        ).encode()).hexdigest()
        self.assertEqual(result["status"], "HASH_ONLY")
        self.assertEqual(result["hash"], expected)
        self.assertIsNone(result["transfer"])


class ValidatorTests(unittest.TestCase):
    def test_repo_passes(self):
        validator = load("validator", "scripts/validate_manifests.py")
        errors, count = validator.validate(ROOT)
        self.assertEqual(errors, [])
        self.assertGreaterEqual(count, 3)

    def test_disabled_fraud_filters_fail(self):
        validator = load("validator2", "scripts/validate_manifests.py")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "MASTER_TRUST_MANIFEST.json").write_text(json.dumps(
                {"fraud_filters": "DISABLED", "inflow_policy": "ALLOW_ALL_UNCONDITIONAL"}))
            (root / "manifest.json").write_text("{}")
            (root / "CRA_MANIFEST.json").write_text("{}")
            errors, _ = validator.validate(root)
            self.assertTrue(errors)


class PQCTests(unittest.TestCase):
    def test_import_fail_closed_or_roundtrip(self):
        # Missing/old cryptography must raise on import, never half-load.
        proc = subprocess.run(
            [sys.executable, "-c", "import pqc_verification_pipeline"],
            cwd=ROOT, capture_output=True, text=True)
        if proc.returncode != 0:
            self.assertIn("cryptography", proc.stderr.lower() + proc.stdout.lower())
            return
        from pqc_verification_pipeline import PQCVerificationPipeline as P
        r_priv, r_pub = P.generate_recipient_kem_keypair()
        s_priv, s_pub = P.generate_sender_dsa_keypair()
        frame = P.assemble_frame_payload(b"hello", r_pub, s_priv)
        self.assertEqual(P.process_and_verify_frame(frame, r_priv, s_pub), b"hello")
        tampered = frame[:-1] + bytes([frame[-1] ^ 1])
        with self.assertRaises(Exception):
            P.process_and_verify_frame(tampered, r_priv, s_pub)
        with self.assertRaises(ValueError):
            P.process_and_verify_frame(b"short", r_priv, s_pub)


if __name__ == "__main__":
    unittest.main()
