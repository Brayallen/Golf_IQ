from ._placeholder import PlaceholderScreen


class DashboardScreen(PlaceholderScreen):
    def __init__(self, master):
        super().__init__(master, "Home / Dashboard", "Dashboard metrics will be added by the performance team.")
