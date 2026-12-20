from setuptools import setup, find_packages

with open('requirements.txt') as f:
    requirements = f.read().splitlines()

setup(
    name='AVLSI-global-routing-project',
    version='1.0',
    package_dir={'': 'src'},
    packages=find_packages('src'),
    install_requires=requirements,
    entry_points={
        'console_scripts': [
            'gen_grid=base.gen_grid:main',
            'route_grid=base.route_grid:main',
        ],
    },
)