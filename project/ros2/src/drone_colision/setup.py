from glob import glob

from setuptools import find_packages, setup

package_name = 'drone_colision'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='David Roque',
    maintainer_email='david.roque@seame.pt',
    description='Collision checks from the camera and the odometry (plane sweep).',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'sweep_view = drone_colision.sweep_view:main',
            'depth_check = drone_colision.depth_check:main',
        ],
    },
)
