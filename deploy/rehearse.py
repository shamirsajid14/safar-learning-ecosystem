"""Exercise the staging Compose file on a disposable internal Docker network."""

import os
import secrets
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

POSTGRES = (
    "postgres@sha256:ce81150802644ddfac1db4da9e63be6f2a3818aa6ee98a7a28838aeea65dc37a"
)
MINIO = "coollabsio/minio@sha256:69b55a1c1c5dc285ce04db96689f5b2102317fc77a50680a1874ca6efd1c87f9"
COMPOSE = str(Path(__file__).with_name("compose.staging.yml").resolve())


def docker(*args: str, stdin: str | None = None, check: bool = True) -> str:
    result = subprocess.run(
        ["docker", *args],
        check=False,
        input=stdin,
        text=True,
        capture_output=True,
        timeout=180,
    )
    if check and result.returncode:
        # Never echo command arguments, configuration files or server logs.
        raise RuntimeError(f"Docker {args[0]} failed: {result.stderr[-600:]}")
    return result.stdout.strip()


def rehearse(image: str, tmp: Path) -> None:
    if not image or any(c.isspace() for c in image) or image.startswith("-"):
        raise ValueError("Supply one local image reference")
    expected = docker("image", "inspect", "-f", "{{.Id}}", image)
    print("Testing", expected, flush=True)
    name = "safar-test-" + secrets.token_hex(6)
    pg, storage, certs = name + "-pg", name + "-s3", name + "-tls"
    compose = ("compose", "-p", name, "-f", COMPOSE)
    runtime, migration = tmp / "runtime.env", tmp / "migration.env"
    ca = tmp / "ca.pem"
    os.environ.update(
        SAFAR_NETWORK=name,
        SAFAR_IMAGE=image,
        SAFAR_CA_FILE=str(ca),
        SAFAR_RUNTIME_ENV=str(runtime),
        SAFAR_MIGRATION_ENV=str(migration),
        POSTGRES_PASSWORD=secrets.token_hex(24),
        MINIO_ROOT_USER="fixture" + secrets.token_hex(6),
        MINIO_ROOT_PASSWORD=secrets.token_hex(24),
    )
    dbpass, ddlpass = secrets.token_hex(24), secrets.token_hex(24)
    runtime.write_text(
        f"DATABASE_URL=postgresql+psycopg://runtime:{dbpass}@pg/safar\n"
        f"MINIO_ROOT_USER={os.environ['MINIO_ROOT_USER']}\n"
        f"MINIO_ROOT_PASSWORD={os.environ['MINIO_ROOT_PASSWORD']}\n"
        f"JWT_SECRET={secrets.token_hex(32)}\nMINIO_ENDPOINT=s3:9000\n"
        "MINIO_BUCKET=safar-rehearsal\nCORS_ORIGINS=https://dashboard.example.org\n"
    )
    migration.write_text(
        f"DATABASE_URL=postgresql+psycopg://migration:{ddlpass}@pg/safar\n"
    )
    docker("network", "create", "--internal", name)
    try:
        docker("volume", "create", certs)
        docker(
            "run",
            "--rm",
            "--network",
            "none",
            "-v",
            certs + ":/tls",
            POSTGRES,
            "sh",
            "-ec",
            "openssl req -x509 -newkey rsa:2048 -nodes -days 1 "
            "-subj /CN=synthetic -addext subjectAltName=DNS:pg,DNS:s3 "
            "-keyout /tls/private.key -out /tls/public.crt; "
            "chown postgres /tls/private.key; chmod 600 /tls/private.key",
        )
        docker(
            "run",
            "-d",
            "--name",
            pg,
            "--network",
            name,
            "--network-alias",
            "pg",
            "-e",
            "POSTGRES_PASSWORD",
            "-e",
            "POSTGRES_DB=safar",
            "-v",
            certs + ":/tls:ro",
            POSTGRES,
            "postgres",
            "-c",
            "ssl=on",
            "-c",
            "ssl_cert_file=/tls/public.crt",
            "-c",
            "ssl_key_file=/tls/private.key",
        )
        docker("cp", pg + ":/tls/public.crt", str(ca))
        docker(
            "run",
            "-d",
            "--name",
            storage,
            "--network",
            name,
            "--network-alias",
            "s3",
            "-e",
            "MINIO_ROOT_USER",
            "-e",
            "MINIO_ROOT_PASSWORD",
            "-v",
            certs + ":/tls",
            MINIO,
            "server",
            "--certs-dir",
            "/tls",
            "/data",
        )
        for _ in range(40):
            if "accepting connections" in docker(
                "exec",
                pg,
                "pg_isready",
                "-h",
                "127.0.0.1",
                "-U",
                "postgres",
                "-d",
                "safar",
                check=False,
            ):
                break
            time.sleep(1)
        docker(
            "exec",
            "-i",
            pg,
            "psql",
            "-v",
            "ON_ERROR_STOP=1",
            "-U",
            "postgres",
            "-d",
            "safar",
            stdin=f"""
               CREATE ROLE migration LOGIN PASSWORD '{ddlpass}';
               CREATE ROLE runtime LOGIN PASSWORD '{dbpass}';
               GRANT CREATE, USAGE ON SCHEMA public TO migration;
               GRANT USAGE ON SCHEMA public TO runtime;
               ALTER DEFAULT PRIVILEGES FOR ROLE migration IN SCHEMA public
                 GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO runtime;
               ALTER DEFAULT PRIVILEGES FOR ROLE migration IN SCHEMA public
                 GRANT USAGE, SELECT ON SEQUENCES TO runtime;
               """,
        )
        docker(*compose, "config", "--quiet")
        docker(*compose, "run", "--rm", "migrate")
        docker(
            "exec",
            pg,
            "psql",
            "-U",
            "postgres",
            "-d",
            "safar",
            "-c",
            "REVOKE INSERT, UPDATE, DELETE ON alembic_version FROM runtime",
        )
        print("Separate migration succeeded", flush=True)
        bad = subprocess.run(
            [
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "-e",
                "JWT_SECRET=short",
                image,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
        )
        if bad.returncode == 0 or "JWT_SECRET" not in bad.stderr:
            raise RuntimeError("Unsafe startup did not fail for the expected reason")
        print("Invalid signing secret refused", flush=True)

        def verify(*, initial: bool = False) -> None:
            docker(*compose, "up", "-d", "--wait", "--wait-timeout", "65", "api")
            api = docker(*compose, "ps", "-q", "api")
            if docker("inspect", "-f", "{{.Image}}", api) != expected:
                raise RuntimeError("Running container does not match the release")
            if (
                docker(
                    "inspect", "-f", "{{.Config.User}} {{.State.Health.Status}}", api
                )
                != "10001:10001 healthy"
            ):
                raise RuntimeError("Expected healthy unprivileged API")
            print(
                docker("exec", api, "python", "-m", "staging_ops", "smoke"), flush=True
            )
            # This marker lives only in the disposable bucket and must survive
            # container replacement. Never write it again during verification.
            marker = (
                "put_object_bytes('probe/persistence', b'synthetic', 'text/plain')"
                if initial
                else "sys.exit(read_object_bytes('probe/persistence') != b'synthetic')"
            )
            docker(
                "exec",
                api,
                "python",
                "-c",
                "import sys; from app.storage import put_object_bytes, read_object_bytes; "
                + marker,
            )

        verify(initial=True)
        docker(*compose, "run", "--rm", "daily")
        docker(*compose, "restart", "api")
        verify()
        print("Daily job and restart passed", flush=True)
        # Simulate a broken candidate without publishing or changing the good image.
        docker(
            "build",
            "-t",
            name + ":broken",
            "-",
            stdin=f"FROM {image}\n"
            "HEALTHCHECK --interval=1s --timeout=1s --retries=1 --start-period=1s CMD exit 1\n",
        )
        os.environ["SAFAR_IMAGE"] = name + ":broken"
        docker(*compose, "up", "-d", "--force-recreate", "api")
        candidate = docker(*compose, "ps", "-q", "api")
        for _ in range(20):
            if (
                docker("inspect", "-f", "{{.State.Health.Status}}", candidate)
                == "unhealthy"
            ):
                break
            time.sleep(1)
        else:
            raise RuntimeError("Broken candidate failed to signal unhealthy")
        os.environ["SAFAR_IMAGE"] = image
        verify()
        print("Unhealthy candidate detected and previous image restored", flush=True)
    finally:
        docker(*compose, "down", "--remove-orphans", check=False)
        docker("rm", "-fv", pg, storage, check=False)
        docker("volume", "rm", certs, check=False)
        docker("network", "rm", name, check=False)
        docker("image", "rm", name + ":broken", check=False)


if __name__ == "__main__":
    with TemporaryDirectory(prefix="safar-s18-") as directory:
        rehearse(
            sys.argv[1] if len(sys.argv) == 2 else "safar-i5:review", Path(directory)
        )
