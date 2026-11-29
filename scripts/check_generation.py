#!/usr/bin/env python3
"""Build an isolated fixture to catch nested-schema and source-JAR regressions."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="avro-generation-") as temporary:
        project = Path(temporary)
        for name in ("build.gradle", "settings.gradle", "gradle.properties"):
            shutil.copy2(root / name, project / name)
        shutil.copytree(root / "gradle", project / "gradle")
        for domain in ("orders", "billing"):
            source = project / "src/main/avro" / domain / "Event.avdl"
            source.parent.mkdir(parents=True)
            source.write_text(
                f'namespace example.{domain};\nschema Event;\n'
                'record Event { string id = ""; }\n', encoding="utf-8"
            )
        subprocess.run(
            [str(root / "gradlew"), "--no-daemon", "-p", str(project),
             "clean", "check", "sourcesJar"], check=True
        )
        for domain in ("orders", "billing"):
            assert (project / f"build/generated-main-avro-avpr/{domain}/Event.avpr").is_file()
            assert (project / f"build/generated-main-avro-java/example/{domain}/Event.java").is_file()
        jars = list((project / "build/libs").glob("*-sources.jar"))
        assert len(jars) == 1, f"Expected one source JAR, got {jars}"
        with zipfile.ZipFile(jars[0]) as archive:
            names = archive.namelist()
            assert len(names) == len(set(names)), "Source JAR has duplicate entries"
            for domain in ("orders", "billing"):
                assert f"example/{domain}/Event.java" in names
                assert f"{domain}/Event.avdl" in names
    print("Nested schema generation and source JAR checks passed.")


if __name__ == "__main__":
    main()
