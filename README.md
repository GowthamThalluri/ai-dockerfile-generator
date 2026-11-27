
# AI-Powered Dockerfile Generator

An AI-powered DevOps automation project that generates Dockerfiles using Python and a locally hosted Large Language Model (LLM) through Ollama.

The application inspects project configuration, generates a Dockerfile, performs static validation, and requests automatic corrections when validation fails.

## Problem Statement

Developers working with different programming languages need suitable Dockerfiles to containerize their applications.

Writing Dockerfiles manually requires knowledge of base images, dependencies, build tools, application startup commands, and container security.

This project explores how Generative AI can automate Dockerfile generation using actual application project information.

## Project Objectives

- Inspect application project files.
- Extract programming language and build configuration.
- Generate Dockerfiles using a local LLM.
- Apply Docker security best practices.
- Validate generated Dockerfiles.
- Automatically request corrections when validation fails.
- Build and test the generated Docker images.

## Architecture

Developer Application Project
        |
        v
Python Project Inspector
        |
        v
Project Configuration
        |
        v
Prompt Engineering
        |
        v
Ollama Python Client
        |
        v
Ollama API
        |
        v
Llama 3.2 Local Model
        |
        v
Generated Dockerfile
        |
        v
Static Validation
        |
        v
Automatic AI Correction
        |
        v
Docker Build
        |
        v
Container Execution

## Technology Stack

- Python 3.14
- Ollama
- Llama 3.2
- Docker
- Java 21
- Maven
- Git and GitHub
- Ubuntu WSL 2

## Development Environment

- Host OS: Windows 11
- Linux environment: Ubuntu WSL 2
- Python application: Ubuntu WSL
- Local LLM runtime: Ollama on Windows
- Ollama API: http://127.0.0.1:11434
- Container runtime: Docker Engine

## Current Implementation

The current implementation supports a Java 21 Maven demonstration project.

### Implemented Features

1. Maven project inspection.
2. Extraction of Java version, project name, version, main class and JAR filename.
3. Dockerfile generation using Ollama and Llama 3.2.
4. Multi-stage Dockerfile generation.
5. Non-root container user requirements.
6. Static Dockerfile validation.
7. Automatic AI correction with a maximum of two retries.
8. Saving validated Dockerfile output.
9. Docker image building and runtime testing.

### Java Maven Test Application

Sample project:

```text
examples/java-maven-demo/
├── pom.xml
└── src/
    └── main/
        └── java/
            └── com/
                └── example/
                    └── App.java
```

The sample application prints:

```text
Hello from Java Maven Application!
AI Dockerfile Generator Project
```

### Verified Dockerfile

The generated and corrected Dockerfile was successfully built and executed.

Verification results:

- Maven build: Successful
- Docker multi-stage build: Successful
- Java application execution: Successful
- Non-root user verification: Successful

The container ran with the following identity:

```text
uid=999(appuser) gid=999(appuser)
```

## Repository Structure

```text
ai-dockerfile-generator/
├── README.md
├── requirements.txt
├── .gitignore
├── generate_dockerfile.py
├── project_inspector.py
├── Dockerfile.generated
└── examples/
    └── java-maven-demo/
        ├── .dockerignore
        ├── pom.xml
        └── src/
            └── main/
                └── java/
                    └── com/
                        └── example/
                            └── App.java
```

Generated Maven build artifacts and Python virtual environments are excluded from Git.

## Setup Instructions

### 1. Start Ollama

Ensure Ollama is running on Windows and the configured model is available.

```bash
ollama list
```

### 2. Clone the repository

```bash
git clone https://github.com/GowthamThalluri/ai-dockerfile-generator.git

cd ai-dockerfile-generator
```

### 3. Create Python virtual environment

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Build the Maven sample

Run from the repository root:

```bash
docker run --rm \
  -v "$PWD/examples/java-maven-demo":/workspace \
  -w /workspace \
  maven:3.9-eclipse-temurin-21 \
  mvn -B clean package
```

### 6. Generate Dockerfile

```bash
python generate_dockerfile.py
```

The application inspects the Maven project, communicates with Ollama, generates a Dockerfile, and performs static validation.

### 7. Build Docker image

```bash
docker build \
  -f Dockerfile.generated \
  -t java-maven-demo:2.0 \
  examples/java-maven-demo
```

### 8. Run the container

```bash
docker run --rm java-maven-demo:2.0
```

## Current Limitations

- Project inspection currently supports the Java Maven demonstration project.
- Application-specific information must be available in the inspected project.
- Static validation checks selected Dockerfile requirements but does not prove complete correctness.
- Generated Dockerfiles must undergo Docker build and runtime testing.
- Python and Node.js project inspection are planned enhancements.

## Project Roadmap

- [x] Install and configure Ollama.
- [x] Download Llama 3.2 models.
- [x] Configure Python in Ubuntu WSL.
- [x] Connect WSL to Windows Ollama API.
- [x] Initialize GitHub repository.
- [x] Integrate Python with Ollama.
- [x] Create Java Maven sample application.
- [x] Implement Maven project inspection.
- [x] Generate multi-stage Dockerfiles.
- [x] Implement static Dockerfile validation.
- [x] Implement automatic AI correction.
- [x] Build and run generated Java Docker image.
- [ ] Improve Dockerfile validation.
- [ ] Add Python project inspection.
- [ ] Add Node.js project inspection.
- [ ] Improve application-aware generation.
- [ ] Add automated tests and CI/CD.

## Disclaimer

AI-generated Dockerfiles must be reviewed, validated and tested before production use.
