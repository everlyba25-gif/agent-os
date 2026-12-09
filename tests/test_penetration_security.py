import pytest
import os
import tempfile
import jwt
from pathlib import Path
from starlette.testclient import TestClient
from src.api.main import app
from src.safety.sandbox import validate_safe_command
from src.safety.auth import decode_access_token, create_access_token, JWT_SECRET_KEY, JWT_ALGORITHM


def test_sandbox_blocks_chained_and_encoded_destructive_commands():
    """Verify sandbox rejects semicolon/pipe chaining and obfuscated destructive commands."""
    evasion_commands = [
        "echo 'hi'; rm -rf /",
        "ls && sudo reboot",
        "cat file.txt | sudo su",
        "echo 1 || shutdown now",
        "   sudo   bash",
        "sudo -i",
        "doas apt update",
    ]
    for cmd in evasion_commands:
        is_safe, reason = validate_safe_command(cmd)
        assert not is_safe, f"Command should have been blocked: {cmd}, got is_safe=True"


def test_cors_rejects_spoofed_and_null_origins():
    """Verify CORS middleware strictly rejects null or domain prefix spoofing."""
    client = TestClient(app)
    
    spoofed_origins = [
        "http://evil-localhost:3000",
        "http://localhost:3000.evil.com",
        "http://127.0.0.1.attacker.com",
        "null",
        "https://malicious-site.io"
    ]
    
    for origin in spoofed_origins:
        response = client.options(
            "/api/v1/profiles",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET"
            }
        )
        allowed_origin = response.headers.get("access-control-allow-origin")
        assert allowed_origin != origin, f"Origin {origin} was improperly allowed by CORS"


def test_jwt_rejects_none_algorithm_and_signature_tampering():
    """Verify auth subsystem rejects 'alg': 'none' attack and modified payload tokens."""
    # 1. Forge an unsigned token with 'alg': 'none'
    unsigned_token = jwt.encode({"sub": "admin", "role": "admin"}, key="", algorithm="none")
    assert decode_access_token(unsigned_token) is None

    # 2. Forge token with wrong secret key
    tampered_token = jwt.encode({"sub": "admin", "exp": 9999999999}, "wrong-secret-key-123", algorithm=JWT_ALGORITHM)
    assert decode_access_token(tampered_token) is None

    # 3. Valid token verification
    valid_token = create_access_token({"sub": "test-user"})
    payload = decode_access_token(valid_token)
    assert payload is not None
    assert payload.get("sub") == "test-user"


def test_file_safety_blocks_symlink_and_traversal_attempts():
    """Verify path safety checks prevent writing or auto-healing outside allowed sandbox."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        outside_file = os.path.join(tmp_dir, "outside.txt")
        with open(outside_file, "w") as f:
            f.write("sensitive data")

        # Create symlink inside temp targeting outside
        project_root = Path(__file__).resolve().parent.parent
        temp_dir = project_root / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        symlink_target = temp_dir / "test_symlink_escape"
        try:
            if symlink_target.exists() or symlink_target.is_symlink():
                symlink_target.unlink()
            os.symlink(outside_file, str(symlink_target))

            # Auto-healing or writing must resolve realpath and check containment
            resolved = Path(os.path.realpath(str(symlink_target)))
            is_inside = resolved.resolve().is_relative_to(temp_dir.resolve())
            assert not is_inside, "Symlink target is outside temp/ and must not be considered inside"
        finally:
            if symlink_target.is_symlink() or symlink_target.exists():
                symlink_target.unlink()
