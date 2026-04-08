import xml.etree.ElementTree as ET
import math
import random

zones_static_agents = [[4.82, -6.30], [4.88, -1.40], [-5.00, -21.58]]

case_number = "1"

mytree = ET.parse(
    "/home/sasm/ros/noetic/system/src/social_nav_sims/scenarios/hospital_case"
    + case_number
    + ".xml"
)

myroot = mytree.getroot()

for zone in zones_static_agents:

    for i in range(0, 1):

        r = 1.5 * random.uniform(0, 1)
        theta = random.uniform(0, 1) * 2 * math.pi

        x = zone[0] + r * math.cos(theta)
        y = zone[1] + (r * math.sin(theta) * 0.5)

        new_field = ET.Element("agent")
        new_field.set("x", str(round(x, 2)))
        new_field.set("y", str(round(y, 2)))
        new_field.set("n", "1")
        new_field.set("dx", "0.1")
        new_field.set("dy", "0.1")
        new_field.set("type", "0")
        new_field.set("staticagent", "1")
        field_col = ET.SubElement(new_field, "addwaypoint")
        field_col.set("id", "front_reception")
        field_des = ET.SubElement(new_field, "addwaypoint")
        field_des.set("id", "mid_hall_2")
        myroot.insert(-1, new_field)

ET.dump(myroot)
tree = ET.ElementTree(myroot)
tree.write(
    open(
        "/home/sasm/ros/noetic/system/src/social_nav_sims/scenarios/hospital_case"
        + case_number
        + "_mod.xml",
        "w",
    ),
    encoding="unicode",
)
