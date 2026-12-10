python3 - <<'EOF'
"""Step 1: the drone's motors and velocity controller move from the worlds into models/x3."""
from pathlib import Path

B = Path('project/ros2/src/drone_bringup')
MODEL, TEST = B / 'models/x3/model.sdf', B / 'test/test_worlds.py'
WORLDS = [B / 'worlds/room_world.sdf', B / 'worlds/outdoor_field.sdf']


def swap(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit(f'{where}: not as expected, nothing changed. Is it origin/main?')
    return text.replace(old, new)


# 1. Cut the plugins out of each world (from the first motor to the end of the
#    velocity controller). They must be the same in every world.
cut, out = None, {}
for world in WORLDS:
    lines = world.read_text().split('\n')
    if not any('multicopter-motor-model' in ln for ln in lines):
        raise SystemExit(f'{world.name}: no motor plugins (already moved?), nothing changed')
    first = next(i for i, ln in enumerate(lines) if 'multicopter-motor-model' in ln) - 1
    vc = next(i for i, ln in enumerate(lines) if 'MulticopterVelocityControl' in ln)
    last = next(i for i in range(vc, len(lines)) if lines[i].strip() == '</plugin>')
    block = lines[first:last + 1]
    if cut is not None and block != cut:
        raise SystemExit(f'{world.name}: its plugins differ from the other world, nothing changed')
    cut = block
    lines[first:last + 1] = [
        '      <!-- Motors and velocity controller: in models/x3/model.sdf, with the model. -->']
    text = swap('\n'.join(lines), 'rotors and plugins untouched',
                'rotors and the plugins in models/x3 untouched', world.name)
    out[world] = text

# 2. Paste them at the end of the model (2 more spaces of indentation).
model = MODEL.read_text()
model = swap(model, '     Unchanged except the prop_N links and joints at the end. -->',
             '     Unchanged except what is added at the end: the prop_N links and joints,\n'
             '     and the plugins that fly it (motors and velocity controller), which\n'
             '     were in each world before. The worlds add the rest: odometry, rotor\n'
             "     speeds, our drone's look and its cameras. -->", MODEL.name)
pasted = '\n'.join('  ' + ln if ln.strip() else ln for ln in cut)
pasted = swap(pasted, "(prop_N in models/x3)", '(prop_N above)', MODEL.name)
model = swap(model, '        </joint>\n    </model>',
             '        </joint>\n\n'
             '        <!-- What flies it: four motors (thrust and torque from rotor speed), the\n'
             "             props' spin, and the velocity controller that turns fc_bridge's\n"
             "             Twist into rotor speeds. Fuel's values, as in Gazebo's\n"
             '             multicopter_velocity_control.sdf example. -->\n'
             + pasted + '\n    </model>', MODEL.name)

# 3. test_worlds.py: look for the drone's plugins inside our models too.
test = TEST.read_text()
test = swap(test, """  sends to (/X3/gazebo/command/twist and /X3/enable): that is the drone;""",
            """  sends to (/X3/gazebo/command/twist and /X3/enable): that is the drone. Its
  plugins are on its <include> or, for our own models (model://x3), in the
  model's .sdf;""", TEST.name)
test = swap(test, '''def velocity_topics(plugin):''', '''def plugins_of(element):
    """
    Return the plugins of a <model> or <include>.

    An <include> of one of our models (model://...) also brings the plugins in
    that model's .sdf: models/x3 carries its own motors and velocity controller.
    """
    plugins = element.findall('plugin')
    uri = text(element, 'uri', '') if element.tag == 'include' else ''
    if uri.startswith('model://'):
        sdf = model_sdf(MODELS_DIR / uri[len('model://'):].split('/')[0])
        model = ElementTree.parse(sdf).getroot().find('model') if sdf and sdf.is_file() else None
        if model is not None:
            plugins += model.findall('plugin')
    return plugins


def velocity_topics(plugin):''', TEST.name)
test = swap(test, "        for plugin in element.findall('plugin'):\n",
            '        for plugin in plugins_of(element):\n', TEST.name)
test = swap(test, "[p for p in element.findall('plugin') if kind(p) == 'OdometryPublisher']",
            "[p for p in plugins_of(element) if kind(p) == 'OdometryPublisher']", TEST.name)

# Everything checked: write.
for path, text in [*out.items(), (MODEL, model), (TEST, test)]:
    path.write_text(text)
    print('changed', path)
EOF