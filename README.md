# AI-Powered Dockerfile Generator

An AI-powered DevOps project that generates Dockerfiles based on the programming language selected by a developer.

## Problem Statement

Developers working with multiple programming languages need suitable Dockerfiles to containerize their applications. Writing these Dockerfiles manually requires knowledge of base images, dependencies, working directories and startup commands.

This project automates the initial Dockerfile generation process using Generative AI.

## Project Objective

Build a Python application that accepts a programming language as input and uses a locally hosted LLM through Ollama to generate a Dockerfile.

## How It Works

1. Developer enters a programming language.
2. Python prepares a structured prompt.
3. The Ollama Python client communicates with the Ollama API.
4. Llama 3.2 generates Dockerfile content.
5. The application displays the generated Dockerfile.

## Architecture

Developer Input -> Python Application -> Ollama Python Client -> Ollama API -> Llama 3.2 -> Generated Dockerfile

## Technology Stack

- Python 3.14
- Ollama
- Llama 3.2 1B
- Docker
- Git and GitHub
- Ubuntu on WSL 2

## Development Environment

- Host OS: Windows 11
- Linux: Ubuntu WSL 2
- LLM runtime: Ollama on Windows
- API: http://127.0.0.1:11434

## Planned Language Support

- Python
- Java
- Node.js
- Ruby on Rails
- Go
- Rust

## Project Roadmap

- [x] Install Ollama
- [x] Download Llama 3.2 models
- [x] Configure Python in Ubuntu WSL
- [x] Connect WSL to Windows Ollama API
- [x] Initialize local Git repository
- [x] Install Python dependencies
- [ ] Implement Dockerfile generation
- [ ] Test multiple programming languages
- [ ] Validate generated Dockerfiles
- [ ] Complete GitHub documentation

## Project Status

Environment setup completed. Python application development is in progress.

## Disclaimer

Generated Dockerfiles are starting points. They must be reviewed and tested before production use.
