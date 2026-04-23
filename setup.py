# setup.py
"""
Setup script for Interview AI Agent
"""
from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="interview-ai-agent",
    version="1.0.0",
    author="Interview AI Team",
    description="Browser-driven AI interview platform using LangGraph and Gemini",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.10",
    install_requires=[
        "langgraph>=0.0.51",
        "google-generativeai>=0.3.0",
        "PyPDF2>=3.0.1",
        "python-docx>=0.8.11",
        "python-dotenv>=1.0.0",
        "python-multipart>=0.0.6",
        "fastapi>=0.104.1",
        "uvicorn>=0.24.0",
    ],
)
