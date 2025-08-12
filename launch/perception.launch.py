from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration

def generate_launch_description():
    # Declare launch arguments
    camera_url = LaunchConfiguration('camera_url')
    udp_port = LaunchConfiguration('udp_port')
    model_path = LaunchConfiguration('model_path')
    target_object = LaunchConfiguration('target_object')
    
    return LaunchDescription([
        # Declare launch arguments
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
            default_value='models/yolov8m.pt',
            description='Path to YOLO model'
        ),
        DeclareLaunchArgument(
            'target_object',
            default_value='bottle',
            description='Target object to detect'
        ),
        
        # Camera node
        Node(
            package='roarm_perception',
            executable='camera_node',
            name='camera_node',
            parameters=[{
                'camera_url': camera_url
            }]
        ),
        
        # Object detector node
        Node(
            package='roarm_perception',
            executable='object_detector_node',
            name='object_detector_node',
            parameters=[{
                'model_path': model_path,
                'target_object': target_object
            }]
        ),
        
        # Distance sensor node
        Node(
            package='roarm_perception',
            executable='distance_sensor_node',
            name='distance_sensor_node',
            parameters=[{
                'udp_port': udp_port
            }]
        )
    ]) 