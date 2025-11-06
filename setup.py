from setuptools import setup, find_packages

setup(
    name="travel-itinerary-generator",
    version="1.0.0",
    description="AI-powered travel itinerary generator with photo integration",
    author="Your Name",
    packages=find_packages(),
    install_requires=[
        "aiohttp>=3.9.1",
        "pillow>=10.1.0",
        "reportlab>=4.0.7",
        "requests>=2.31.0",
    ],
    python_requires=">=3.8",
)