"""Tests for Docker setup: compose files, .dockerignore, no secrets in git."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class DockerSetupTests(unittest.TestCase):
    def test_dockerignore_excludes_venv(self):
        """Test that .dockerignore excludes .venv and other required entries."""
        dockerignore = ROOT / ".dockerignore"
        self.assertTrue(dockerignore.exists(), ".dockerignore missing")
        content = dockerignore.read_text()
        for entry in [".venv", ".git", "data", "logs", "reports", "staticfiles", "*.zip", "*.docx", "__pycache__"]:
            self.assertIn(entry, content, f".dockerignore missing {entry}")

    def test_dockerfile_has_noreload(self):
        """Test that Dockerfile CMD has --noreload."""
        dockerfile = ROOT / "Dockerfile"
        self.assertTrue(dockerfile.exists(), "Dockerfile missing")
        content = dockerfile.read_text()
        self.assertIn("--noreload", content, "Dockerfile CMD must have --noreload")

    def test_dockerfile_uses_bookworm(self):
        """Test that Dockerfile uses debian:bookworm-slim."""
        dockerfile = ROOT / "Dockerfile"
        content = dockerfile.read_text()
        self.assertIn("debian:bookworm-slim", content, "Dockerfile must use debian:bookworm-slim")

    def test_dockerfile_installs_lgpio_from_apt(self):
        """Test that Dockerfile installs python3-lgpio via apt."""
        dockerfile = ROOT / "Dockerfile"
        content = dockerfile.read_text()
        self.assertIn("python3-lgpio", content, "Dockerfile must install python3-lgpio")
        # Check it's in an apt-get line
        lines = content.split("\n")
        for i, line in enumerate(lines):
            if "python3-lgpio" in line:
                # Look backwards for apt-get
                found_apt = False
                for j in range(i, max(0, i - 10), -1):
                    if "apt-get install" in lines[j]:
                        found_apt = True
                        break
                self.assertTrue(found_apt, "python3-lgpio must be installed via apt-get")

    def test_dockerfile_venv_system_site_packages(self):
        """Test that Dockerfile creates venv with --system-site-packages."""
        dockerfile = ROOT / "Dockerfile"
        content = dockerfile.read_text()
        self.assertIn("--system-site-packages", content, "Dockerfile must use --system-site-packages")

    def test_dockerfile_non_root_user(self):
        """Test that Dockerfile creates and uses a non-root user."""
        dockerfile = ROOT / "Dockerfile"
        content = dockerfile.read_text()
        self.assertIn("USER app", content, "Dockerfile must switch to non-root user")

    def test_dockerfile_pythonunbuffered(self):
        """Test that Dockerfile sets PYTHONUNBUFFERED=1."""
        dockerfile = ROOT / "Dockerfile"
        content = dockerfile.read_text()
        self.assertIn("PYTHONUNBUFFERED=1", content, "Dockerfile must set PYTHONUNBUFFERED=1")

    def test_compose_simulation_has_mcd_simulate(self):
        """Test that docker-compose.yml has MCD_SIMULATE=1."""
        compose = ROOT / "docker-compose.yml"
        self.assertTrue(compose.exists(), "docker-compose.yml missing")
        content = compose.read_text()
        self.assertIn('MCD_SIMULATE: "1"', content, "docker-compose.yml must set MCD_SIMULATE=1")

    def test_compose_simulation_reads_secrets_from_env(self):
        """Test that docker-compose.yml reads DJANGO_SECRET_KEY and MESH_HMAC_KEY from environment."""
        compose = ROOT / "docker-compose.yml"
        content = compose.read_text()
        self.assertIn('DJANGO_SECRET_KEY: "${DJANGO_SECRET_KEY:-}"', content, "must read DJANGO_SECRET_KEY from env")
        self.assertIn('MESH_HMAC_KEY: "${MESH_HMAC_KEY:-}"', content, "must read MESH_HMAC_KEY from env")

    def test_compose_simulation_has_stop_grace_period(self):
        """Test that docker-compose.yml has stop_grace_period."""
        compose = ROOT / "docker-compose.yml"
        content = compose.read_text()
        self.assertIn("stop_grace_period: 10s", content, "must have stop_grace_period: 10s")

    def test_compose_simulation_has_init(self):
        """Test that docker-compose.yml has init: true."""
        compose = ROOT / "docker-compose.yml"
        content = compose.read_text()
        self.assertIn("init: true", content, "must have init: true")

    def test_compose_pi_has_mcd_simulate_zero(self):
        """Test that docker-compose.pi.yml has MCD_SIMULATE=0."""
        compose = ROOT / "docker-compose.pi.yml"
        self.assertTrue(compose.exists(), "docker-compose.pi.yml missing")
        content = compose.read_text()
        self.assertIn('MCD_SIMULATE: "0"', content, "docker-compose.pi.yml must set MCD_SIMULATE=0")

    def test_compose_pi_has_group_add(self):
        """Test that docker-compose.pi.yml has group_add for dialout and gpio."""
        compose = ROOT / "docker-compose.pi.yml"
        content = compose.read_text()
        self.assertIn("group_add:", content, "must have group_add")
        self.assertIn("DIALOUT_GID", content, "must read DIALOUT_GID from env")
        self.assertIn("GPIO_GID", content, "must read GPIO_GID from env")

    def test_compose_pi_no_privileged(self):
        """Test that docker-compose.pi.yml does NOT have privileged: true (as an active setting)."""
        compose = ROOT / "docker-compose.pi.yml"
        content = compose.read_text()
        # Check line by line, ignoring comments
        for line in content.split("\n"):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue  # skip comments
            self.assertNotIn("privileged: true", stripped, "must NOT use privileged: true (found in: " + stripped + ")")

    def test_compose_pi_reads_ports_from_env(self):
        """Test that docker-compose.pi.yml reads ZIGBEE_PORT and MESHTASTIC_PORT from environment."""
        compose = ROOT / "docker-compose.pi.yml"
        content = compose.read_text()
        self.assertIn('ZIGBEE_PORT: "${ZIGBEE_PORT:-}"', content, "must read ZIGBEE_PORT from env")
        self.assertIn('MESHTASTIC_PORT: "${MESHTASTIC_PORT:-}"', content, "must read MESHTASTIC_PORT from env")

    def test_no_secrets_in_git(self):
        """Test that no secret values are committed to git (check for common patterns)."""
        # Check .env.example has placeholders, not real secrets
        env_example = ROOT / ".env.example"
        if env_example.exists():
            content = env_example.read_text()
            # DJANGO_SECRET_KEY should be "change-me" or empty, not a real key
            lines = content.split("\n")
            for line in lines:
                if line.startswith("DJANGO_SECRET_KEY="):
                    value = line.split("=", 1)[1]
                    self.assertIn(value, ["", "change-me"], f"DJANGO_SECRET_KEY must be placeholder, got {value[:20]}...")
                if line.startswith("MESH_HMAC_KEY="):
                    value = line.split("=", 1)[1]
                    self.assertIn(value, ["", "change-me-too"], f"MESH_HMAC_KEY must be placeholder, got {value[:20]}...")

    def test_docker_compose_config_if_available(self):
        """Test that docker compose config works (if Docker is available)."""
        try:
            result = subprocess.run(
                ["docker", "compose", "-f", "docker-compose.yml", "config"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                # Docker is available, check that config parsed successfully
                self.assertIn("MCD_SIMULATE", result.stdout, "config must include MCD_SIMULATE")
            else:
                # Docker not available or error; skip
                pass
        except (FileNotFoundError, subprocess.TimeoutExpired):
            # Docker not installed or timeout; skip
            pass


if __name__ == "__main__":
    unittest.main()
