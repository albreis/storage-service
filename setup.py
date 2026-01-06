from setuptools import setup, find_packages

setup(
    name="module-upload",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "boto3",
        "requests",
    ],
    author="MundiSync",
    description="Unified storage module for S3 and MinIO",
)
