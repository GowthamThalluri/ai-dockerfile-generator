import xml.etree.ElementTree as ET
from pathlib import Path
import json


def inspect_maven_project(project_dir: str) -> dict:
    """
    Inspect a Maven project and extract useful Dockerfile information.
    """

    project_path = Path(project_dir).resolve()
    pom_file = project_path / "pom.xml"

    if not pom_file.is_file():
        raise FileNotFoundError(
            f"Maven pom.xml not found: {pom_file}"
        )

    tree = ET.parse(pom_file)
    root = tree.getroot()

    namespace = {
        "m": "http://maven.apache.org/POM/4.0.0"
    }

    def get_text(element, path):
        node = element.find(path, namespace)
        return node.text.strip() if node is not None and node.text else None

    # Basic Maven project information
    group_id = (
        get_text(root, "m:groupId")
        or get_text(root, "m:parent/m:groupId")
    )

    artifact_id = get_text(root, "m:artifactId")

    version = (
        get_text(root, "m:version")
        or get_text(root, "m:parent/m:version")
    )

    properties = root.find("m:properties", namespace)

    java_version = None

    if properties is not None:
        java_version = (
            get_text(root, "m:properties/m:maven.compiler.release")
            or get_text(root, "m:properties/m:maven.compiler.target")
            or get_text(root, "m:properties/m:maven.compiler.source")
        )

    # Extract the application's main class
    main_class = None

    plugins = root.findall(
        "m:build/m:plugins/m:plugin",
        namespace
    )

    for plugin in plugins:
        plugin_name = get_text(plugin, "m:artifactId")

        if plugin_name == "maven-jar-plugin":
            main_class = get_text(
                plugin,
                "m:configuration/m:archive/m:manifest/m:mainClass"
            )
            break

    # Identify generated JAR files
    target_dir = project_path / "target"

    jar_files = []

    if target_dir.is_dir():
        jar_files = [
            file.name
            for file in target_dir.glob("*.jar")
            if not file.name.startswith("original-")
        ]

    # Extract declared dependencies
    dependencies = []

    dependency_nodes = root.findall(
        "m:dependencies/m:dependency",
        namespace
    )

    for dependency in dependency_nodes:
        dependencies.append({
            "groupId": get_text(dependency, "m:groupId"),
            "artifactId": get_text(dependency, "m:artifactId"),
            "version": get_text(dependency, "m:version")
        })

    # Identify Java source files
    source_dir = project_path / "src/main/java"

    source_files = []

    if source_dir.is_dir():
        source_files = [
            str(file.relative_to(project_path))
            for file in source_dir.rglob("*.java")
        ]

    return {
        "project_type": "Java",
        "build_tool": "Maven",
        "group_id": group_id,
        "artifact_id": artifact_id,
        "version": version,
        "java_version": java_version,
        "main_class": main_class,
        "jar_files": jar_files,
        "dependencies": dependencies,
        "source_files": source_files,
        "application_port": None
    }


if __name__ == "__main__":

    project_directory = "examples/java-maven-demo"

    try:
        project_info = inspect_maven_project(project_directory)

        print("\nMaven Project Information:\n")
        print(json.dumps(project_info, indent=4))

    except (FileNotFoundError, ET.ParseError, OSError) as error:
        print(f"Project inspection failed: {error}")