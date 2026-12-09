"""
The room's floor surfaces: the flow sensor's quality, and what the rangefinder sees.

A floor map is a YAML file of named surfaces, each with a flow quality (0-255),
and rectangles saying where each surface lies and how high its top is above the
floor (0 if not given). Later rectangles win where they overlap; anywhere not
covered is the default surface, on the floor.
"""

import yaml  # type: ignore[import-untyped]


class FloorMap:
    """Look up the surface under a position: its flow quality and its height."""

    def __init__(self, data):
        self.qualities = {name: s['quality'] for name, s in data['surfaces'].items()}
        self.default = self.qualities[data['default']]
        self.areas = []
        for area in data.get('areas', []):
            if area['surface'] not in self.qualities:
                raise ValueError(f"unknown surface '{area['surface']}' in an area")
            height = float(area.get('height', 0.0))
            if height < 0.0:
                raise ValueError(f"negative height in area '{area.get('name', '?')}'")
            self.areas.append((area['surface'], area['x'], area['y'], height))

    @classmethod
    def load(cls, path):
        """Read a floor map file."""
        with open(path) as f:
            return cls(yaml.safe_load(f))

    def area_at(self, x, y):
        """Return (surface, height) of the area under (x, y), or None on the bare floor."""
        for surface, (x0, x1), (y0, y1), height in reversed(self.areas):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return surface, height
        return None

    def quality(self, x, y):
        """Return the flow quality of the surface under (x, y)."""
        area = self.area_at(x, y)
        return self.qualities[area[0]] if area else self.default

    def height(self, x, y):
        """Return how high the surface under (x, y) is above the floor, in m."""
        area = self.area_at(x, y)
        return area[1] if area else 0.0
