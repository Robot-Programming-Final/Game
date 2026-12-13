from setuptools import setup

package_name = 'robot_info2'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Student',
    maintainer_email='student@todo.todo',
    description='ROS2 listener for keyboard control',
    license='TODO',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'robot_info2_node = robot_info2.robot_info2_node:main'
        ],
    },
)