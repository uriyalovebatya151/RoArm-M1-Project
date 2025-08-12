from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch.launch_description_sources import PythonLaunchDescriptionSource
import os
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    # Get the package share directory
    pkg_share = get_package_share_directory('roarm_perception')
    
    # Declare launch arguments
    camera_url = LaunchConfiguration('camera_url')
    udp_port = LaunchConfiguration('udp_port')
    model_path = LaunchConfiguration('model_path')
    target_object = LaunchConfiguration('target_object')
    
    # Declare launch arguments
    return LaunchDescription([
        # System-wide launch arguments
        DeclareLaunchArgument(
            'camera_url',
            default_value='http://192.168.1.100/stream',
            description='URL for the ESP32-CAM stream'
        ),
        DeclareLaunchArgument(
            'udp_port',
            default_value='12345',
            description='UDP port for distance sensor'
        ),
        DeclareLaunchArgument(
            'model_path',
            default_value=PathJoinSubstitution([pkg_share, 'models', 'yolov8m.pt']),
            description='Path to YOLO model'
        ),
        DeclareLaunchArgument(
            'target_object',
            default_value='bottle',
            description='Target object to detect'
        ),
        
        # Include the perception system launch file
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource([
                PathJoinSubstitution([pkg_share, 'launch', 'perception.launch.py'])
            ]),
            launch_arguments={
                'camera_url': camera_url,
                'udp_port': udp_port,
                'model_path': model_path,
                'target_object': target_object
            }.items()
        ),
        
        # Main robot control node
        Node(
            package='roarm_control',
            executable='robot_control_node',
            name='robot_control_node',
            parameters=[{
                'use_sim_time': False,
                'control_frequency': 100.0,  # Hz
                'joint_limits': {
                    'base': {'min': -180.0, 'max': 180.0},
                    'shoulder': {'min': -90.0, 'max': 90.0},
                    'elbow': {'min': -90.0, 'max': 90.0},
                    'wrist': {'min': -90.0, 'max': 90.0},
                    'gripper': {'min': 0.0, 'max': 100.0}
                }
            }],
            output='screen'
        ),
        
        # Arm controller node
        Node(
            package='roarm_control',
            executable='arm_controller_node',
            name='arm_controller_node',
            parameters=[{
                'use_sim_time': False,
                'control_frequency': 100.0,  # Hz
                'gripper_speed': 50.0,  # mm/s
                'joint_speed': 30.0,  # deg/s
            }],
            output='screen'
        ),
        
        # State machine node for task execution
        Node(
            package='roarm_control',
            executable='state_machine_node',
            name='state_machine_node',
            parameters=[{
                'use_sim_time': False,
                'state_update_frequency': 10.0,  # Hz
                'approach_distance': 0.45,  # meters
                'centering_threshold': 10,  # pixels
            }],
            output='screen'
        ),
        
        # RViz for visualization (optional)
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['-d', PathJoinSubstitution([pkg_share, 'config', 'roarm.rviz'])],
            output='screen'
        )
    ]) 