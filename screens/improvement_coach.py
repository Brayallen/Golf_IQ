from ._placeholder import PlaceholderScreen


class ImprovementCoachScreen(PlaceholderScreen):
    def __init__(self, master):
        super().__init__(master, "Improvement Coach", "Practice recommendations will be added by the improvement coach team.")
