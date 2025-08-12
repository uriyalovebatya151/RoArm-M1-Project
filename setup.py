from setuptools import setup
import os
from glob import glob

package_name = 'roarm_control_system'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='roarm',
    maintainer_email='roarm@example.com',
    description='ROS2 nodes for RoArm perception system',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'camera_node = roarm_perception.camera_node:main',
            'object_detector_node = roarm_perception.object_detector_node:main',
            'distance_sensor_node = roarm_perception.distance_sensor_node:main',
            'ik_solver_node = roarm_control_system.controller.ik_solver_node:main',
            'point_transformer = roarm_control_system.controller.point_transformer:main',
        ],
    },
) 
