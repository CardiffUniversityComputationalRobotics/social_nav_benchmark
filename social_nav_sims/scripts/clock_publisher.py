#! /usr/bin/env python3

import rospy
import time
from rosgraph_msgs.msg import Clock
from jsk_rviz_plugins.msg import OverlayText
from std_msgs.msg import ColorRGBA
from math import trunc

class ClockPublisher:
    def __init__(self):

        # ! PUBLISHERS
        self.overlay_pub = rospy.Publisher("/text_sample", OverlayText, queue_size=1)
        

        # ! SUBSCRIBER
        self.clock_sub = rospy.Subscriber(
            "/clock", Clock, self.clock_callback, queue_size=5
        )


    def clock_callback(self, msg):

        clock_sec = msg.clock.secs

        clock_min = trunc(clock_sec/60)

        clock_sec = clock_sec - (clock_min*60)

        text = OverlayText()

        text.width = 450
        text.height = 70
        text.left = 800
        text.top = 425
        text.text_size = 24
        text.line_width = 2
        text.font = "DejaVu Sans Mono"
        if clock_sec<10:
            text.text = """Time =  %s:0%s
            """ % (str(clock_min), str(clock_sec))
        else:
            text.text = """Time =  %s:%s
            """ % (str(clock_min), str(clock_sec))
        text.fg_color = ColorRGBA(0, 0, 0, 1.0)
        text.bg_color = ColorRGBA(1, 1, 1, 0.5)

        self.overlay_pub.publish(text)
    
    def run(self):
        while not rospy.is_shutdown():
            time.sleep(0.01)
            rospy.spin()

if __name__ == "__main__":
    rospy.init_node("clock_publisher")

    clock_publisher = ClockPublisher()
    clock_publisher.run()