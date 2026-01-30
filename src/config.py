import json
from pathlib import Path

class ConfigVal:
    def __init__(self, default, min, max):
        self.val = float(default)
        self.min = float(min)
        self.max = float(max)

    def __float__(self):
        return self.val

class Config:
    def __init__(self):
        self.camera_distance = ConfigVal(300, 100, 500)
        self.camera_height = ConfigVal(90, 0, 300)
        self.camera_fov = ConfigVal(75, 20, 120)
        self.camera_bird_fov = ConfigVal(60, 20, 120)

        self.camera_lean_height_scale = ConfigVal(1.0, 0, 1)
        self.camera_lean_dist_scale = ConfigVal(0.1, 0, 1)
        self.camera_lean_min_height_clamp = ConfigVal(300, 0, 500)

        self.use_car_colors = True
        self.car_blue_color = (0.0, 0.5, 1.0, 1.0)
        self.car_orange_color = (1.0, 0.0, 0.0, 1.0)
        
        self.show_ball_prediction = False
        self.show_controls = False

    def save_to_file(self, filepath=None):
        if filepath is None:
            filepath = Path(__file__).parent / "config.json"
        
        data = {}
        for name, obj in self.__dict__.items():
            if isinstance(obj, ConfigVal):
                data[name] = obj.val
            elif isinstance(obj, tuple) and all(isinstance(x, float) for x in obj):
                data[name] = obj
            else:
                data[name] = obj
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=4)

    def load_from_file(self, filepath=None):
        if filepath is None:
            filepath = Path(__file__).parent / "config.json"
        
        if not Path(filepath).exists():
            return
        
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        for name, value in data.items():
            if hasattr(self, name):
                if name in ["show_ball_prediction", "show_controls", "use_car_colors"]:
                    setattr(self, name, bool(value))
                else:
                    attr = getattr(self, name)
                    if isinstance(attr, ConfigVal):
                        attr.val = float(value)
                    elif isinstance(attr, tuple):
                        setattr(self, name, tuple(value))