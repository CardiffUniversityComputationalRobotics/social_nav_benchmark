/*! \file octomap_laser_scan.cpp
 * \brief Merge data from different laser_scan messages to incrementally build
 * an FilteredOctomap.
 *
 * \date November 07, 2022
 * \author Juan David Hernandez Vega, HernandezVegaJ@cardiff.ac.uk
 * \author Steven Alexander Silva Mendoza, silvas1@cardiff.ac.uk
 *
 * \details Purpose: Merge data from different laser_scan messages to
 * incrementally build an Octomap.
 *  Based on laser_octomap (Guillem Vallicrosa & J.D. Hernandez Vega, University
 * of Girona)
 */

#include <filtered_octomap.h>

//!  Constructor.
/*!
 * Load map parameters.
 * Subscribers to odometry and laser scan
 * Publishers to visualize the FilteredOctomap.
 */
FilteredOctomap::FilteredOctomap()
    : nh_(),
      local_nh_("~"),
      fixed_frame_("/fixed_frame"),
      robot_frame_("/robot_frame"),
      map_frame_("/map"),
      odometry_topic_("/odom_topic"),
      octree_(NULL),
      octree_resol_(1.0),
      mapping_max_range_(5),
      initialized_(false),
      visualize_free_space_(false),
      rviz_timer_(0.0),
      social_agent_radius_(0.4),
      social_agents_topic_("/pedsim_simulator/simulated_agents"),
      min_z_pc_(0.05),
      max_z_pc_(1.0)
{
    //=======================================================================
    // Get parameters
    //=======================================================================
    local_nh_.param("resolution", octree_resol_, octree_resol_);
    local_nh_.param("map_frame", map_frame_, map_frame_);
    local_nh_.param("fixed_frame", fixed_frame_, fixed_frame_);
    local_nh_.param("robot_frame", robot_frame_, robot_frame_);
    local_nh_.param("visualize_free_space", visualize_free_space_,
                    visualize_free_space_);
    local_nh_.param("odom_topic", odometry_topic_, odometry_topic_);
    local_nh_.param("rviz_timer", rviz_timer_, rviz_timer_);
    local_nh_.param("point_cloud_topics", point_cloud_topics_,
                    point_cloud_topics_);
    local_nh_.param("point_cloud_frames", point_cloud_frames_,
                    point_cloud_frames_);
    local_nh_.param("mapping_max_range", mapping_max_range_,
                    mapping_max_range_);
    local_nh_.param("social_agent_radius", social_agent_radius_, social_agent_radius_);
    local_nh_.param("social_agents_topic", social_agents_topic_, social_agents_topic_);
    local_nh_.param("min_z_pc", min_z_pc_, min_z_pc_);
    local_nh_.param("max_z_pc", max_z_pc_, max_z_pc_);

    // Transforms TF and catch the static transform from vehicle to laser_scan
    // sensor
    // tf_listener_.setExtrapolationLimit(ros::Duration(0.2));
    int count(0);
    ros::Time t;
    std::string err = "";

    if (point_cloud_frames_.size() == point_cloud_topics_.size())
    {
        for (unsigned int i = 0; i < point_cloud_frames_.size(); i++)
        {
            PointCloudExtended *point_cloud_info = new PointCloudExtended();
            point_cloud_info->frame = point_cloud_frames_[i];
            point_cloud_info->topic = point_cloud_topics_[i];

            // Get the corresponding tf
            count = 0;
            err = "cannot find tf from " + robot_frame_ + "to " +
                  point_cloud_info->frame;

            tf_listener_.getLatestCommonTime(robot_frame_, point_cloud_info->frame, t,
                                             &err);

            initialized_ = false;
            do
            {
                try
                {
                    tf_listener_.lookupTransform(
                        robot_frame_, point_cloud_info->frame, t,
                        point_cloud_info->tf_robot_to_point_cloud);
                    initialized_ = true;
                }
                catch (std::exception e)
                {
                    tf_listener_.waitForTransform(robot_frame_, point_cloud_info->frame,
                                                  ros::Time::now(), ros::Duration(1.0));
                    tf_listener_.getLatestCommonTime(robot_frame_,
                                                     point_cloud_info->frame, t, &err);
                    count++;
                    ROS_WARN("%s:\n\tCannot find tf from %s to %s\n",
                             ros::this_node::getName().c_str(), robot_frame_.c_str(),
                             point_cloud_info->frame.c_str());
                }
                if (count > 10)
                {
                    ROS_ERROR("%s\n\tNo transform found. Aborting...",
                              ros::this_node::getName().c_str());
                    exit(-1);
                }
            } while (ros::ok() && !initialized_);
            ROS_WARN("%s:\n\ttf from %s to %s OK\n",
                     ros::this_node::getName().c_str(), robot_frame_.c_str(),
                     point_cloud_info->frame.c_str());

            point_clouds_info_.push_back(point_cloud_info);
        }
    }

    //=======================================================================
    // Octree
    //=======================================================================
    octree_ = new octomap::OcTree(octree_resol_);
    ROS_WARN("%s:\n\tLoaded\n", ros::this_node::getName().c_str());
    octree_->setProbHit(0.7);
    octree_->setProbMiss(0.4);
    octree_->setClampingThresMin(0.1192);
    octree_->setClampingThresMax(0.971);

    //=======================================================================
    // Publishers
    //=======================================================================
    octomap_marker_pub_ = local_nh_.advertise<visualization_msgs::MarkerArray>(
        "octomap_map", 2, true);
    relevant_agents_pub_ = local_nh_.advertise<pedsim_msgs::AgentStates>("relevant_agents", 1, true);

    ROS_INFO_STREAM("TILL HERE");

    //=======================================================================
    // Subscribers
    //=======================================================================

    // Agent states callback
    agent_states_sub_ = nh_.subscribe(social_agents_topic_, 1,
                                      &FilteredOctomap::agentStatesCallback, this);

    // Odometry data (feedback)
    odom_sub_ =
        nh_.subscribe(odometry_topic_, 1, &FilteredOctomap::odomCallback, this);
    nav_sts_available_ = false;
    if (!nav_sts_available_)
        ROS_WARN("%s:\n\tWaiting for odometry\n",
                 ros::this_node::getName().c_str());
    ros::Rate loop_rate(10);
    while (ros::ok() && !nav_sts_available_)
    {
        ros::spinOnce();
        loop_rate.sleep();
    }

    ROS_INFO_STREAM("TILL HERE=========");
    ROS_WARN("%s:\n\tOdometry received\n", ros::this_node::getName().c_str());

    for (std::vector<PointCloudExtended *>::iterator point_cloud_it =
             point_clouds_info_.begin();
         point_cloud_it != point_clouds_info_.end(); point_cloud_it++)
    {
        PointCloudExtended *point_cloud_info = *point_cloud_it;
        point_cloud_info->sub = nh_.subscribe(
            point_cloud_info->topic, 10, &FilteredOctomap::pointCloudCallback, this);
    }

    //=======================================================================
    // Services
    //=======================================================================
    save_binary_octomap_srv_ = local_nh_.advertiseService(
        "save_binary", &FilteredOctomap::saveBinaryOctomapSrv, this);
    save_full_octomap_srv_ = local_nh_.advertiseService(
        "save_full", &FilteredOctomap::saveFullOctomapSrv, this);
    get_binary_octomap_srv_ = local_nh_.advertiseService(
        "get_binary", &FilteredOctomap::getBinaryOctomapSrv, this);

    // Timer for publishing
    if (rviz_timer_ > 0.0)
    {
        timer_ = nh_.createTimer(ros::Duration(rviz_timer_),
                                 &FilteredOctomap::timerCallback, this);
    }
}

//! Destructor.
FilteredOctomap::~FilteredOctomap()
{
    ROS_INFO("%s:\n\tOctree has been deleted\n",
             ros::this_node::getName().c_str());
    delete octree_;
}

//! LaserScan callback.
/*!
 * Callback for receiving the laser scan data (taken from octomap_server)
 */
void FilteredOctomap::pointCloudCallback(
    const sensor_msgs::PointCloud2::ConstPtr &cloud)
{

    ROS_INFO_STREAM("PROCESSING POINTCLOUD");
    //
    // ground filtering in base frame
    //
    PCLPointCloud pc; // input cloud for filtering and ground-detection
    pcl::fromROSMsg(*cloud, pc);

    float minX = -0.6, minY = -12, minZ = -0.6;
    float maxX = 0.6, maxY = 12, maxZ = 0.6;

    if (social_agents_in_radius_.agent_states.size() > 0)
    {
        for (int i = 0; i < social_agents_in_radius_.agent_states.size(); i++)
        {

            std::string err = "cannot find transform from agent to camera frame";

            tf::StampedTransform transform;
            ros::Time t;

            try
            {
                tf_listener_.getLatestCommonTime(cloud->header.frame_id, "agent_" + std::to_string(social_agents_in_radius_.agent_states[i].id), t,
                                                 &err);
                tf_listener_.lookupTransform(cloud->header.frame_id, "agent_" + std::to_string(social_agents_in_radius_.agent_states[i].id),
                                             t, transform);

                // Z -> X
                // X -> Y
                // Y -> -Z
                pcl::CropBox<pcl::PointXYZ> boxFilter;
                boxFilter.setMin(Eigen::Vector4f(minX, minY, minZ, 0));
                boxFilter.setMax(Eigen::Vector4f(maxX, maxY, maxZ, 0));
                boxFilter.setInputCloud(pc.makeShared());
                boxFilter.setTranslation(Eigen::Vector3f(transform.getOrigin().x(), transform.getOrigin().y(), transform.getOrigin().z()));
                boxFilter.setNegative(true);
                boxFilter.filter(pc);
            }
            catch (tf::TransformException &ex)
            {

                ROS_ERROR_STREAM("Transform error of sensor data: "
                                 << ex.what() << ", quitting callback");
                return;
            }
        }
    }
    // ROS_INFO_STREAM("ABOUT TO PROCESS AGENTS FINISHED");

    ros::Time t;
    std::string err = "cannot find transform from robot_frame to scan frame";

    tf::StampedTransform sensorToWorldTf;
    try
    {
        tf_listener_.getLatestCommonTime(fixed_frame_, cloud->header.frame_id, t,
                                         &err);
        //        tf_listener_.lookupTransform(robot_frame_,
        //        laser_scan_msg->header.frame_id, t,
        //                                     tf_robot_to_laser_scan);

        tf_listener_.lookupTransform(fixed_frame_, cloud->header.frame_id, t,
                                     sensorToWorldTf);
    }
    catch (tf::TransformException &ex)
    {
        ROS_ERROR_STREAM("Transform error of sensor data: "
                         << ex.what() << ", quitting callback");
        return;
    }

    Eigen::Matrix4f sensorToWorld;
    pcl_ros::transformAsMatrix(sensorToWorldTf, sensorToWorld);

    pcl::PassThrough<PCLPoint> pass_z;
    pass_z.setFilterFieldName("z");
    pass_z.setFilterLimits(min_z_pc_, max_z_pc_); // TODO

    PCLPointCloud pc_ground;    // segmented ground plane
    PCLPointCloud pc_nonground; // everything else

    // directly transform to map frame:
    pcl::transformPointCloud(pc, pc, sensorToWorld);

    pass_z.setInputCloud(pc.makeShared());
    pass_z.filter(pc);

    pc_nonground = pc;

    // pc_nonground is empty without ground segmentation
    pc_ground.header = pc.header;
    pc_nonground.header = pc.header;

    insertScan(sensorToWorldTf.getOrigin(), pc_ground, pc_nonground);
    //
    //    double total_elapsed = (ros::WallTime::now() - startTime).toSec();
    //    ROS_DEBUG("Pointcloud insertion in OctomapServer done (%zu+%zu pts
    //    (ground/nonground), %f sec)",
    //              pc_ground.size(), pc_nonground.size(), total_elapsed);
    //
    //    publishAll(cloud->header.stamp);
}

void FilteredOctomap::insertScan(const tf::Point &sensorOriginTf,
                                 const PCLPointCloud &ground,
                                 const PCLPointCloud &nonground)
{
    octomap::point3d sensorOrigin = octomap::pointTfToOctomap(sensorOriginTf);

    if (!octree_->coordToKeyChecked(sensorOrigin, m_updateBBXMin) ||
        !octree_->coordToKeyChecked(sensorOrigin, m_updateBBXMax))
    {
        ROS_ERROR_STREAM("Could not generate Key for origin " << sensorOrigin);
    }

#ifdef COLOR_OCTOMAP_SERVER
    unsigned char *colors = new unsigned char[3];
#endif

    // instead of direct scan insertion, compute update to filter ground:
    octomap::KeySet free_cells, occupied_cells;

    // all other points: free on ray, occupied on endpoint:
    double m_maxRange(mapping_max_range_); // TODO
    for (PCLPointCloud::const_iterator it = nonground.begin();
         it != nonground.end(); ++it)
    {
        octomap::point3d point(it->x, it->y, it->z); // TODO
        // maxrange check
        if ((m_maxRange < 0.0) || ((point - sensorOrigin).norm() <= m_maxRange))
        {
            // free cells
            if (octree_->computeRayKeys(sensorOrigin, point, m_keyRay))
            {
                free_cells.insert(m_keyRay.begin(), m_keyRay.end());
            }
            // occupied endpoint
            octomap::OcTreeKey key;
            if (octree_->coordToKeyChecked(point, key))
            {
                occupied_cells.insert(key);

                updateMinKey(key, m_updateBBXMin);
                updateMaxKey(key, m_updateBBXMax);
            }
        }
        else
        {
            // ray longer than maxrange:;
            octomap::point3d new_end =
                sensorOrigin + (point - sensorOrigin).normalized() * m_maxRange;
            if (octree_->computeRayKeys(sensorOrigin, new_end, m_keyRay))
            {
                free_cells.insert(m_keyRay.begin(), m_keyRay.end());

                octomap::OcTreeKey endKey;
                if (octree_->coordToKeyChecked(new_end, endKey))
                {
                    free_cells.insert(endKey);
                    updateMinKey(endKey, m_updateBBXMin);
                    updateMaxKey(endKey, m_updateBBXMax);
                }
                else
                {
                    ROS_ERROR_STREAM("Could not generate Key for endpoint " << new_end);
                }
            }
        }
    }

    // mark free cells only if not seen occupied in this cloud
    for (octomap::KeySet::iterator it = free_cells.begin(),
                                   end = free_cells.end();
         it != end; ++it)
    {
        if (occupied_cells.find(*it) == occupied_cells.end())
        {
            octree_->updateNode(*it, false);
        }
    }

    // now mark all occupied cells:
    for (octomap::KeySet::iterator it = occupied_cells.begin(),
                                   end = occupied_cells.end();
         it != end; it++)
    {
        octree_->updateNode(*it, true);
    }
}

//! Odometry callback.
/*!
 * Callback for getting updated vehicle odometry.
 */
void FilteredOctomap::odomCallback(const nav_msgs::OdometryConstPtr &odom_msg)
{
    ROS_INFO_STREAM("GHETTING ODOM");
    if (!nav_sts_available_)
        nav_sts_available_ = true;

    robot_odometry_ = odom_msg;
    ROS_INFO_STREAM("GOOOT OFOM");
}

//! Agent States callback.
/*!
 * Callback for getting updated agent states.
 */
void FilteredOctomap::agentStatesCallback(const pedsim_msgs::AgentStatesConstPtr &agent_states_msg)
{

    ROS_INFO_STREAM("AGEEENTS");

    if (nav_sts_available_)
    {
        agent_states_ = agent_states_msg;
        ROS_INFO_STREAM("AGEEENTSKKKK");

        std::vector<pedsim_msgs::AgentState> agent_state_vector;

        social_agents_in_radius_vector_.clear();

        for (int i = 0; i < agent_states_msg->agent_states.size(); i++)
        {
            // this->isAgentInRFOV(agent_states_msg->agent_states[i]);

            double d_robot_agent = std::sqrt(std::pow(agent_states_msg->agent_states[i].pose.position.x - robot_odometry_->pose.pose.position.x, 2) +
                                             std::pow(agent_states_msg->agent_states[i].pose.position.y - robot_odometry_->pose.pose.position.y, 2));

            if (d_robot_agent < mapping_max_range_ + 2)
            {
                social_agents_in_radius_vector_.push_back(agent_states_msg->agent_states[i]);
            }
        }

        social_agents_in_radius_.agent_states = social_agents_in_radius_vector_;
    }

    ROS_INFO_STREAM("AGEEENTS");
}

//! Time callback.
/*!
 * Callback for publishing the map periodically using the FilteredOctomap RViz plugin.
 */
void FilteredOctomap::timerCallback(const ros::TimerEvent &e)
{
    // Declare message
    octomap_msgs::Octomap msg;
    octomap_msgs::binaryMapToMsg(*octree_, msg);
    msg.header.stamp = ros::Time::now();
    msg.header.frame_id = fixed_frame_;
    publishMap();
}

//! Save binary service
/*!
 * Service for saving the binary Octomap into the home folder
 */
bool FilteredOctomap::saveBinaryOctomapSrv(std_srvs::Empty::Request &req,
                                           std_srvs::Empty::Response &res)
{
    // Saves current octree_ in home folder
    std::string fpath(getenv("HOME"));
    octree_->writeBinary(fpath + "/map_laser_octomap.bt");
    return true;
}

//! Save binary service
/*!
 * Service for saving the full Octomap into the home folder
 */
bool FilteredOctomap::saveFullOctomapSrv(std_srvs::Empty::Request &req,
                                         std_srvs::Empty::Response &res)
{
    // Saves current octree_ in home folder (full probabilities)
    std::string fpath(getenv("HOME"));
    octree_->write(fpath + "/map_laser_octomap.ot");
    return true;
}

//! Get binary service
/*!
 * Service for getting the binary Octomap
 */
bool FilteredOctomap::getBinaryOctomapSrv(OctomapSrv::Request &req,
                                          OctomapSrv::GetOctomap::Response &res)
{
    ROS_INFO("%s:\n\tSending binary map data on service request\n",
             ros::this_node::getName().c_str());
    res.map.header.frame_id = fixed_frame_;
    res.map.header.stamp = ros::Time::now();

    if (!octomap_msgs::binaryMapToMsg(*octree_, res.map))
        return false;

    return true;
}

//! Publish the map
/*!
 * Service for saving the binary of the Octomap into the home folder
 */
void FilteredOctomap::publishMap()
{
    // Declare message and resize
    visualization_msgs::MarkerArray occupiedNodesVis;
    occupiedNodesVis.markers.resize(octree_->getTreeDepth() + 1);

    // Octree limits for height map
    double min_x, min_y, max_x, max_y, min_z_, max_z_;
    octree_->getMetricMin(min_x, min_y, min_z_);
    octree_->getMetricMax(max_x, max_y, max_z_);

    // Traverse all leafs in the tree:
    for (octomap::OcTree::iterator it = octree_->begin(octree_->getTreeDepth()),
                                   end = octree_->end();
         it != end; ++it)
    {
        if (octree_->isNodeOccupied(*it))
        {
            double x = it.getX();
            double y = it.getY();
            double z = it.getZ();

            // Create marker:
            unsigned idx = it.getDepth();
            assert(idx < occupiedNodesVis.markers.size());

            geometry_msgs::Point cubeCenter;
            cubeCenter.x = x;
            cubeCenter.y = y;
            cubeCenter.z = z;

            occupiedNodesVis.markers[idx].points.push_back(cubeCenter);
        }

        if (!ros::ok())
            break;
    }
    // Finish Headers and options
    for (unsigned i = 0; i < occupiedNodesVis.markers.size(); ++i)
    {
        double size = octree_->getNodeSize(i);

        occupiedNodesVis.markers[i].header.frame_id = fixed_frame_;
        occupiedNodesVis.markers[i].header.stamp = ros::Time::now();
        occupiedNodesVis.markers[i].ns = fixed_frame_;
        occupiedNodesVis.markers[i].id = i;
        occupiedNodesVis.markers[i].type = visualization_msgs::Marker::CUBE_LIST;
        occupiedNodesVis.markers[i].scale.x = size;
        occupiedNodesVis.markers[i].scale.y = size;
        occupiedNodesVis.markers[i].scale.z = size;
        occupiedNodesVis.markers[i].color.r = 0.5;
        occupiedNodesVis.markers[i].color.g = 0.5;
        occupiedNodesVis.markers[i].color.b = 0.5;
        occupiedNodesVis.markers[i].color.a = 1.0;

        if (occupiedNodesVis.markers[i].points.size() > 0)
            occupiedNodesVis.markers[i].action = visualization_msgs::Marker::ADD;
        else
            occupiedNodesVis.markers[i].action = visualization_msgs::Marker::DELETE;

        if (!ros::ok())
            break;
    }

    // Publish it
    octomap_marker_pub_.publish(occupiedNodesVis);
}

//! Main function
int main(int argc, char **argv)
{
    //=======================================================================
    // Override SIGINT handler
    //=======================================================================
    signal(SIGINT, stopNode);

    // Init ROS node
    ros::init(argc, argv, "filtered_octomap");
    ros::NodeHandle private_nh("~");

    // Constructor
    FilteredOctomap mapper;

    // Spin
    ros::spin();

    // Exit main function without errors
    return 0;
}
