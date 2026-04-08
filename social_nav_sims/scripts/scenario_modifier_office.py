import xml.etree.ElementTree as ET
import math
import random

zones_static_agents_y = [[6.75, 13.82], [-21.38, 12.14]]

zones_static_agents_x = [[-0.17, 18.9], [-3.02, 2.1]]

case_number = "1"

mytree = ET.parse(
    "/home/sasm/ros/noetic/system/src/social_nav_sims/scenarios/office_case"
    + case_number
    + ".xml"
)

myroot = mytree.getroot()

for zone in zones_static_agents_y:

    r = 1 * random.uniform(0, 1)
    theta = random.uniform(0, 1) * 2 * math.pi

    x = zone[0]
    y = zone[1] + (r * math.sin(theta) * 1)

    new_field = ET.Element("agent")
    new_field.set("x", str(round(x, 2)))
    new_field.set("y", str(round(y, 2)))
    new_field.set("n", "1")
    new_field.set("dx", "0.1")
    new_field.set("dy", "0.1")
    new_field.set("type", "0")
    new_field.set("staticagent", "1")
    field_col = ET.SubElement(new_field, "addwaypoint")
    field_col.set("id", "office_1")
    field_des = ET.SubElement(new_field, "addwaypoint")
    field_des.set("id", "office_2")
    myroot.insert(-1, new_field)

for zone in zones_static_agents_x:

    r = 1 * random.uniform(0, 1)
    theta = random.uniform(0, 1) * 2 * math.pi

    x = zone[0] + (r * math.cos(theta) * 1)
    y = zone[1]

    new_field = ET.Element("agent")
    new_field.set("x", str(round(x, 2)))
    new_field.set("y", str(round(y, 2)))
    new_field.set("n", "1")
    new_field.set("dx", "0.1")
    new_field.set("dy", "0.1")
    new_field.set("type", "0")
    new_field.set("staticagent", "1")
    field_col = ET.SubElement(new_field, "addwaypoint")
    field_col.set("id", "office_1")
    field_des = ET.SubElement(new_field, "addwaypoint")
    field_des.set("id", "office_2")
    myroot.insert(-1, new_field)

ET.dump(myroot)
tree = ET.ElementTree(myroot)
tree.write(
    open(
        "/home/sasm/ros/noetic/system/src/social_nav_sims/scenarios/office_case"
        + case_number
        + "_mod.xml",
        "w",
    ),
    encoding="unicode",
)
