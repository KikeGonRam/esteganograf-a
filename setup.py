from setuptools import find_packages, setup

setup(
    name="steganografia_avanzada",
    version="0.2.0",
    description="Esteganografía en imágenes, audio, PDF, ZIP y DOCX con cifrado por contraseña",
    author="KikeGonRam",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.12",
    install_requires=[
        "numpy",
        "pillow",
        "cryptography",
        "pydub",
        "pypdf",
        "python-docx",
        "pymongo",
        'audioop-lts; python_version >= "3.13"',
    ],
)
