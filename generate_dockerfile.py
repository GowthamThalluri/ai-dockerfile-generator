
import json
import re
import shlex
from pathlib import Path

import ollama

from project_inspector import inspect_maven_project


# ==================================================
# 1. CONFIGURATION
# ==================================================

MODEL_NAME = "llama3.2:latest"

ROOT_DIR = Path(__file__).resolve().parent

PROJECT_DIR = ROOT_DIR / "examples" / "java-maven-demo"

OUTPUT_FILE = ROOT_DIR / "Dockerfile.generated"

CANDIDATE_FILE = ROOT_DIR / "Dockerfile.generated.candidate"

MAX_REPAIR_ATTEMPTS = 2


# ==================================================
# 2. DOCKERFILE GENERATION PROMPT
# ==================================================

PROMPT = """
Act as a senior DevOps engineer and Docker expert.

Generate a secure, optimized, multi-stage Dockerfile
for the actual Java Maven project described below.

ACTUAL PROJECT INFORMATION:

{project_information}

STRICT REQUIREMENTS:

1. BUILDER STAGE

- Use maven:3.9-eclipse-temurin-21 as the builder image.
- Name the stage builder.
- Set WORKDIR to /build.
- Copy pom.xml into the builder.
- Copy the src directory into the builder.
- Build using:
  mvn -B -DskipTests package

2. RUNTIME STAGE

- Use eclipse-temurin:21-jre as the runtime image.
- Name the stage runtime.
- Set WORKDIR to /app.
- Do not install Maven in the runtime stage.

3. SECURITY

- Create a group named appuser using groupadd.
- Create a system user named appuser using useradd.
- Create both before copying the application artifact.
- Use the Debian-compatible user management commands.
- Never use Alpine adduser or addgroup commands.
- Never run the application as root.

4. APPLICATION ARTIFACT

- Use the actual JAR filename supplied in the project information.
- The JAR is located inside /build/target/.
- Copy it to /app/app.jar.
- Use exactly this COPY pattern:

  COPY --from=builder --chown=appuser:appuser /build/target/ACTUAL_JAR_NAME /app/app.jar

- Replace ACTUAL_JAR_NAME with the real JAR filename.

5. RUNTIME USER

- Switch to USER appuser:appuser.
- Ensure the user exists before switching to it.
- Ensure the copied JAR belongs to appuser.

6. APPLICATION STARTUP

Use:

CMD ["java", "-jar", "/app/app.jar"]

7. DOCKER BEST PRACTICES

- Use exactly two stages: builder and runtime.
- Do not mix Alpine and Debian package managers.
- Do not install unnecessary packages.
- Do not invent dependencies.
- Use COPY --from=builder for the application artifact.
- Do not invent application ports.
- Do not add EXPOSE because the application port is unknown.

OUTPUT RULES:

- Return only Dockerfile instructions.
- Do not use Markdown code fences.
- Do not provide explanations.
- Do not invent application details.
- Do not claim that the Dockerfile has been tested.

Generate the complete Dockerfile using the supplied project information.
"""


# ==================================================
# 3. EXTRACT DOCKERFILE
# ==================================================

def extract_dockerfile(content: str) -> str:
    """
    Extract Dockerfile instructions from the model response.
    Remove Markdown code fences and trailing explanations.
    """

    code_blocks = re.findall(
        r"```(?:dockerfile)?[ \t]*\n(.*?)```",
        content,
        flags=re.IGNORECASE | re.DOTALL
    )

    candidates = code_blocks if code_blocks else [content]

    dockerfile_content = None

    for candidate in candidates:

        if re.search(r"(?im)^\s*FROM\s+", candidate):
            dockerfile_content = candidate
            break

    if dockerfile_content is None:
        raise ValueError(
            "Model response does not contain a Dockerfile FROM instruction."
        )

    lines = dockerfile_content.strip().splitlines()

    start_index = next(
        (
            index
            for index, line in enumerate(lines)
            if re.match(r"^\s*FROM\s+", line, re.IGNORECASE)
        ),
        None
    )

    if start_index is None:
        raise ValueError("Dockerfile FROM instruction not found.")

    instructions = re.compile(
        r"^(FROM|ARG|RUN|CMD|LABEL|EXPOSE|ENV|ADD|COPY|"
        r"ENTRYPOINT|VOLUME|USER|WORKDIR|ONBUILD|"
        r"STOPSIGNAL|HEALTHCHECK|SHELL)\s+",
        re.IGNORECASE
    )

    cleaned_lines = []
    continuation = False

    for line in lines[start_index:]:

        stripped = line.strip()

        if not stripped:
            cleaned_lines.append(line)

        elif stripped.startswith("#"):
            cleaned_lines.append(line)

        elif instructions.match(stripped) or continuation:
            cleaned_lines.append(line)

        else:
            break

        continuation = stripped.endswith("\\")

    result = "\n".join(cleaned_lines).strip()

    if not result:
        raise ValueError("Extracted Dockerfile is empty.")

    return result


# ==================================================
# 4. DOCKERFILE VALIDATION
# ==================================================

def validate_dockerfile(
    dockerfile: str,
    project_information: dict
) -> list:
    """
    Perform static validation of the generated Java Maven Dockerfile.

    Static validation does not replace docker build or runtime tests.
    """

    issues = []

    # Normalize line continuations for validation.
    normalized = re.sub(
        r"\\[ \t]*\n[ \t]*",
        " ",
        dockerfile
    )

    # --------------------------------------------------
    # CHECK 1: BUILD STAGES
    # --------------------------------------------------

    from_matches = list(
        re.finditer(
            r"(?im)^FROM\s+(\S+)(?:\s+AS\s+(\S+))?",
            normalized
        )
    )

    if len(from_matches) != 2:
        issues.append("Expected exactly two FROM instructions.")
        return issues

    builder_image = from_matches[0].group(1)
    builder_alias = from_matches[0].group(2)

    runtime_image = from_matches[1].group(1)
    runtime_alias = from_matches[1].group(2)

    if builder_image != "maven:3.9-eclipse-temurin-21":
        issues.append("Incorrect Maven builder image.")

    if (builder_alias or "").lower() != "builder":
        issues.append("Builder stage must be named builder.")

    if runtime_image != "eclipse-temurin:21-jre":
        issues.append("Incorrect Java runtime image.")

    if (runtime_alias or "").lower() != "runtime":
        issues.append("Runtime stage must be named runtime.")

    builder_stage = normalized[:from_matches[1].start()]

    runtime_stage = normalized[from_matches[1].start():]

    # --------------------------------------------------
    # CHECK 2: MAVEN BUILDER
    # --------------------------------------------------

    if not re.search(
        r"(?im)^WORKDIR\s+/build\s*$",
        builder_stage
    ):
        issues.append("Builder WORKDIR must be /build.")

    if not re.search(
        r"(?im)^COPY\s+pom\.xml\b",
        builder_stage
    ):
        issues.append("Maven pom.xml must be copied.")

    if not re.search(
        r"(?im)^COPY\s+src\b",
        builder_stage
    ):
        issues.append("Java source directory must be copied.")

    if not re.search(
        r"(?im)^RUN\s+mvn\b.*\bpackage\b",
        builder_stage
    ):
        issues.append("Maven package command is missing.")

    # --------------------------------------------------
    # CHECK 3: ACTUAL JAR COPY
    # --------------------------------------------------

    jar_files = project_information.get("jar_files", [])

    if len(jar_files) != 1:

        issues.append(
            "Expected exactly one identifiable JAR."
        )

    else:

        actual_jar = jar_files[0]

        expected_source = f"/build/target/{actual_jar}"

        artifact_copy_found = False
        artifact_copy_position = None

        for match in re.finditer(
            r"(?im)^COPY\s+.+$",
            runtime_stage
        ):

            line = match.group(0).strip()

            try:
                tokens = shlex.split(line)
            except ValueError:
                continue

            options = [
                token for token in tokens[1:]
                if token.startswith("--")
            ]

            paths = [
                token for token in tokens[1:]
                if not token.startswith("--")
            ]

            if (
                "--from=builder" in options
                and "--chown=appuser:appuser" in options
                and len(paths) == 2
            ):

                source, destination = paths

                if (
                    source == expected_source
                    and destination == "/app/app.jar"
                ):

                    artifact_copy_found = True

                    artifact_copy_position = match.start()

                    break

        if not artifact_copy_found:

            issues.append(
                f"Incorrect JAR copy. Expected {expected_source} "
                "to /app/app.jar with builder source "
                "and appuser ownership."
            )

    # --------------------------------------------------
    # CHECK 4: RUNTIME WORKDIR
    # --------------------------------------------------

    if not re.search(
        r"(?im)^WORKDIR\s+/app\s*$",
        runtime_stage
    ):
        issues.append("Runtime WORKDIR must be /app.")

    # --------------------------------------------------
    # CHECK 5: USER AND GROUP CREATION
    # --------------------------------------------------

    group_creation = re.search(
        r"(?im)^RUN\b[^\n]*\bgroupadd\b[^\n]*\bappuser\b",
        runtime_stage
    )

    user_creation = re.search(
        r"(?im)^RUN\b[^\n]*\buseradd\b[^\n]*\bappuser\b",
        runtime_stage
    )

    user_instruction = re.search(
        r"(?im)^USER\s+(\S+)",
        runtime_stage
    )

    if not group_creation:
        issues.append("Runtime stage must create the appuser group.")

    if not user_creation:
        issues.append("Runtime stage must create the appuser account.")

    if group_creation and user_creation:

        if group_creation.start() > user_creation.start():
            issues.append(
                "Group must be created before the application user."
            )

    # Both group and user must be created before artifact COPY.
    if artifact_copy_position is not None:

        if (
            group_creation
            and group_creation.start() > artifact_copy_position
        ):
            issues.append(
                "Application group must be created before artifact COPY."
            )

        if (
            user_creation
            and user_creation.start() > artifact_copy_position
        ):
            issues.append(
                "Application user must be created before artifact COPY."
            )

    # --------------------------------------------------
    # CHECK 6: USER INSTRUCTION
    # --------------------------------------------------

    if not user_instruction:

        issues.append("Non-root USER instruction is missing.")

    else:

        username = user_instruction.group(1).split(":")[0]

        if username.lower() in ("root", "0"):
            issues.append("Application must not run as root.")

        elif username != "appuser":
            issues.append("Runtime user must be appuser.")

        if artifact_copy_position is not None:

            if user_instruction.start() < artifact_copy_position:
                issues.append(
                    "USER must appear after the artifact COPY instruction."
                )

    # --------------------------------------------------
    # CHECK 7: STARTUP COMMAND
    # --------------------------------------------------

    cmd_match = re.search(
        r"(?im)^CMD\s+(\[.*\])\s*$",
        runtime_stage
    )

    if not cmd_match:

        issues.append("Docker exec-form CMD is missing.")

    else:

        try:

            command = json.loads(cmd_match.group(1))

            expected_command = [
                "java",
                "-jar",
                "/app/app.jar"
            ]

            if command != expected_command:
                issues.append(
                    "CMD must execute java -jar /app/app.jar."
                )

        except json.JSONDecodeError:

            issues.append(
                "CMD must contain valid JSON array syntax."
            )

    # --------------------------------------------------
    # CHECK 8: APPLICATION PORT
    # --------------------------------------------------

    if project_information.get("application_port") is None:

        if re.search(
            r"(?im)^EXPOSE\s+",
            normalized
        ):
            issues.append(
                "EXPOSE is present although the application port is unknown."
            )

    # --------------------------------------------------
    # CHECK 9: UNNECESSARY ROOT OR PACKAGE COMMANDS
    # --------------------------------------------------

    if re.search(
        r"(?im)^USER\s+root\b",
        runtime_stage
    ):
        issues.append("Runtime stage explicitly switches to root.")

    if re.search(
        r"(?im)^RUN\s+(?:apt-get|apk|yum|dnf)\b",
        runtime_stage
    ):
        issues.append(
            "Unnecessary package installation detected in runtime stage."
        )

    return issues


# ==================================================
# 5. GENERATE AND AUTOMATICALLY CORRECT DOCKERFILE
# ==================================================

def generate_dockerfile() -> tuple:
    """
    Inspect Maven project, generate Dockerfile and retry
    generation when static validation reports problems.
    """

    print("\nInspecting Java Maven project...")

    project_information = inspect_maven_project(
        str(PROJECT_DIR)
    )

    print("\nProject information:")

    print(
        json.dumps(
            project_information,
            indent=4
        )
    )

    if project_information.get("build_tool") != "Maven":
        raise ValueError(
            "This generator version supports Maven projects only."
        )

    if project_information.get("java_version") != "21":
        raise ValueError(
            "This generator currently expects Java version 21."
        )

    jar_files = project_information.get("jar_files", [])

    if len(jar_files) != 1:
        raise ValueError(
            "Expected exactly one generated JAR. "
            "Build the Maven application first."
        )

    actual_jar = jar_files[0]

    actual_jar_path = PROJECT_DIR / "target" / actual_jar

    if not actual_jar_path.is_file():
        raise FileNotFoundError(
            f"Generated JAR not found: {actual_jar_path}"
        )

    prompt = PROMPT.format(
        project_information=json.dumps(
            project_information,
            indent=4
        )
    )

    messages = [
        {
            "role": "user",
            "content": prompt
        }
    ]

    # Initial generation plus a maximum of two correction attempts.
    for attempt in range(MAX_REPAIR_ATTEMPTS + 1):

        print(f"\nGeneration attempt: {attempt + 1}")
        print(f"Using model: {MODEL_NAME}")

        response = ollama.chat(
            model=MODEL_NAME,
            messages=messages,
            options={
                "temperature": 0.1
            }
        )

        dockerfile = extract_dockerfile(
            response.message.content
        )

        issues = validate_dockerfile(
            dockerfile,
            project_information
        )

        if not issues:

            print("\nVALIDATION: PASSED")

            return dockerfile, []

        print("\nVALIDATION: FAILED")

        for issue in issues:
            print(f"[ERROR] {issue}")

        if attempt == MAX_REPAIR_ATTEMPTS:

            print("\nMaximum correction attempts reached.")

            return dockerfile, issues

        # Append the previous AI response.
        messages.append({
            "role": "assistant",
            "content": response.message.content
        })

        # Ask the AI to correct only the reported problems.
        repair_prompt = f"""
Your previous Dockerfile failed static validation.

ACTUAL PROJECT INFORMATION:
{json.dumps(project_information, indent=4)}

VALIDATION ERRORS:
{json.dumps(issues, indent=4)}

Correct ALL reported errors.

MANDATORY REQUIREMENTS:

1. Use exactly these stages:
   FROM maven:3.9-eclipse-temurin-21 AS builder
   FROM eclipse-temurin:21-jre AS runtime

2. Create the group:
   groupadd --system appuser

3. Create the user:
   useradd --system --gid appuser
   --home-dir /app --no-create-home appuser

4. Create the group and user BEFORE copying the JAR.

5. Copy the actual JAR with:
   COPY --from=builder --chown=appuser:appuser
   /build/target/{actual_jar} /app/app.jar

6. Run as:
   USER appuser:appuser

7. Use:
   CMD ["java", "-jar", "/app/app.jar"]

8. Do not add EXPOSE because the application port is unknown.

9. Preserve the correct Maven build stage.

Return the COMPLETE corrected Dockerfile only.
No Markdown fences or explanations.
"""

        messages.append({
            "role": "user",
            "content": repair_prompt
        })

    raise RuntimeError("Dockerfile generation failed.")


# ==================================================
# 6. MAIN APPLICATION
# ==================================================

def main():

    try:

        dockerfile, issues = generate_dockerfile()

        print("\nGenerated Dockerfile:\n")

        print(dockerfile)

        if issues:

            # Preserve the last failed response separately.
            CANDIDATE_FILE.write_text(
                dockerfile + "\n",
                encoding="utf-8"
            )

            print("\nVALIDATION: FAILED")

            for issue in issues:
                print(f"[ERROR] {issue}")

            print(
                f"\nUnapproved candidate saved to: {CANDIDATE_FILE}"
            )

            print(
                "\nDocker build is blocked. "
                "The previously accepted Dockerfile was preserved."
            )

            return

        # Save only after all static checks pass.
        OUTPUT_FILE.write_text(
            dockerfile + "\n",
            encoding="utf-8"
        )

        # Remove an older failed candidate if one exists.
        if CANDIDATE_FILE.exists():
            CANDIDATE_FILE.unlink()

        print("\nVALIDATION: STATIC CHECKS PASSED")

        print(f"Approved Dockerfile saved to: {OUTPUT_FILE}")

        print(
            "\nIMPORTANT: Static validation passed. "
            "An actual Docker build and runtime test "
            "are still required."
        )

    except ollama.ResponseError as error:

        print(f"\nOllama API error: {error}")

    except FileNotFoundError as error:

        print(f"\nProject file error: {error}")

    except (ValueError, OSError) as error:

        print(f"\nApplication error: {error}")

    except Exception as error:

        print(
            f"\nUnexpected error: "
            f"{type(error).__name__}: {error}"
        )


# ==================================================
# 7. APPLICATION ENTRY POINT
# ==================================================

if __name__ == "__main__":
    main()
