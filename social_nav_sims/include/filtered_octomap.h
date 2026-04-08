

// Boost
#include <boost/shared_ptr.hpp>

// ROS2
#include "rclcpp/rclcpp.hpp"

// ROS2 LaserScan tools
#include <laser_geometry/laser_geometry.hpp>
#include <cmath>

// ROS2 messages
#include <geometry_msgs/msg/pose.hpp>
#include <message_filters/subscriber.h>
#include <nav_msgs/msg/occupancy_grid.hpp>
#include <nav_msgs/msg/odometry.hpp>
#include <sensor_msgs/msg/laser_scan.hpp>
#include <sensor_msgs/msg/point_cloud.hpp>
#include <std_msgs/msg/bool.hpp>
#include <std_msgs/msg/color_rgba.hpp>
#include <std_msgs/msg/int8.hpp>
#include <visualization_msgs/msg/marker_array.hpp>

// ROS2 services
#include <std_srvs/srv/empty.h>

// ROS2 tf
#include "tf2_ros/transform_broadcaster.h"

// Octomap
#include <octomap/octomap.h>
#include <octomap_msgs/conversions.h>
#include <octomap_msgs/srv/get_octomap.h>
typedef octomap_msgs::srv::GetOctomap OctomapSrv;
#include <octomap/Pointcloud.h>
#include <octomap_ros/conversions.hpp>

// PCL
#include <pcl/conversions.h>
#include <pcl/filters/extract_indices.h>
#include <pcl/filters/passthrough.h>
#include <pcl/io/pcd_io.h>
#include <pcl/point_types.h>
#include <pcl/sample_consensus/method_types.h>
#include <pcl/sample_consensus/model_types.h>
#include <pcl/segmentation/sac_segmentation.h>
#include <pcl_conversions/pcl_conversions.h>
#include <pcl_ros/transforms.hpp>
#include <pcl/kdtree/kdtree_flann.h>
#include <pcl/filters/crop_box.h>
#include <sensor_msgs/msg/point_cloud2.hpp>

// PEDSIM
#include <pedsim_msgs/msg/agent_states.hpp>

#include <signal.h>

typedef pcl::PointXYZ PCLPoint;
typedef pcl::PointCloud<pcl::PointXYZ> PCLPointCloud;
typedef octomap::OcTree OcTreeT;

void stopNode(int sig)
{
    ros::shutdown();
    exit(0);
}

struct PointCloudExtended
{
    std::string topic;
    std::string frame;
    tf::StampedTransform tf_robot_to_point_cloud;
    ros::Subscriber sub;
};

//!  FilteredOctomap class.
/*!
 * Autopilot Laser FilteredOctomap.
 * Create an FilteredOctomap using information from laser scans.
 */
class FilteredOctomap
{
public:
    //! Constructor
    FilteredOctomap();
    //! Destructor
    virtual ~FilteredOctomap();
    //! Callback for getting the point_cloud data
    void pointCloudCallback(const sensor_msgs::PointCloud2ConstPtr &cloud);
    //! Callback for getting current vehicle odometry
    void odomCallback(const nav_msgs::OdometryConstPtr &odom_msg);
    //! Callback for getting current agent states
    void agentStatesCallback(const pedsim_msgs::AgentStatesConstPtr &agent_states_msg);
    //! Periodic callback to publish the map for visualization.
    void timerCallback(const ros::TimerEvent &e);
    void insertScan(const tf::Point &sensorOriginTf, const PCLPointCloud &ground,
                    const PCLPointCloud &nonground);
    //! Service to save a binary Octomap (.bt)
    bool saveBinaryOctomapSrv(std_srvs::Empty::Request &req,
                              std_srvs::Empty::Response &res);
    //! Service to save a full Octomap (.ot)
    bool saveFullOctomapSrv(std_srvs::Empty::Request &req,
                            std_srvs::Empty::Response &res);
    //! Service to get a binary Octomap
    bool getBinaryOctomapSrv(OctomapSrv::Request &req,
                             OctomapSrv::GetOctomap::Response &res);
    //! Publish the FilteredOctomap
    void publishMap();

private:
    // ROS
    ros::NodeHandle nh_, local_nh_;
    ros::Publisher octomap_marker_pub_, relevant_agents_pub_;
    ros::Subscriber odom_sub_, agent_states_sub_;
    ros::ServiceServer save_binary_octomap_srv_, save_full_octomap_srv_,
        get_binary_octomap_srv_;
    ros::Timer timer_;

    // ROS tf
    tf::TransformListener tf_listener_;

    // Names
    std::string map_frame_, fixed_frame_, robot_frame_,
        odometry_topic_, social_agents_topic_;

    // Point Clouds
    std::vector<std::string> point_cloud_topics_, point_cloud_frames_;
    std::vector<PointCloudExtended *> point_clouds_info_;

    // ROS Messages
    sensor_msgs::PointCloud cloud_;

    nav_msgs::OdometryConstPtr robot_odometry_;

    // pedsim messages
    pedsim_msgs::AgentStatesConstPtr agent_states_;

    pedsim_msgs::AgentStates social_agents_in_radius_;
    std::vector<pedsim_msgs::AgentState> social_agents_in_radius_vector_;

    double social_agent_radius_;

    // Octree
    octomap::OcTree *octree_;
    double octree_resol_, rviz_timer_;
    octomap::OcTreeKey m_updateBBXMin;
    octomap::OcTreeKey m_updateBBXMax;
    octomap::KeyRay m_keyRay; // temp storage for ray casting
    double mapping_max_range_, min_z_pc_, max_z_pc_;

    // Flags
    bool initialized_;
    bool nav_sts_available_;
    bool visualize_free_space_;

protected:
    inline static void updateMinKey(const octomap::OcTreeKey &in,
                                    octomap::OcTreeKey &min)
    {
        for (unsigned i = 0; i < 3; ++i)
            min[i] = std::min(in[i], min[i]);
    };
    inline static void updateMaxKey(const octomap::OcTreeKey &in,
                                    octomap::OcTreeKey &max)
    {
        for (unsigned i = 0; i < 3; ++i)
            max[i] = std::max(in[i], max[i]);
    };
};