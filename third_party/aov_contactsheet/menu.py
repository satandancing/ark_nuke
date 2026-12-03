import nuke

if nuke.GUI:
    menu_item = nuke.menu("Nodes").findItem("Other")
    if menu_item is not None:
        menu_item.addCommand("AOVContactsheet", 'nuke.createNode("AOV_Contactsheet")')