from ajna_cloud.capabilities import Registry

registry = Registry()
registry.capability("app.plants.write", "Change plants", tables=["app_plants"])
registry.starter_role("plant_editor", base="member", capabilities=["app.plants.write"])
# The client's "staff" people have the base role member only.
