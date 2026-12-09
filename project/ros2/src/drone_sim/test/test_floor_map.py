"""Tests for the floor map: plain Python, no ROS needed."""

from drone_sim.floor_map import FloorMap
import pytest

DATA = {
    'default': 'carpet',
    'surfaces': {'carpet': {'quality': 100}, 'mat': {'quality': 60},
                 'table': {'quality': 0}},
    'areas': [
        {'surface': 'table', 'x': [0.0, 2.0], 'y': [0.0, 1.0]},
        {'surface': 'mat', 'x': [1.5, 2.5], 'y': [0.5, 1.5]},
    ],
}


def test_default_surface_outside_every_area():
    assert FloorMap(DATA).quality(-3.0, -3.0) == 100


def test_inside_an_area():
    assert FloorMap(DATA).quality(0.5, 0.5) == 0


def test_later_area_wins_where_they_overlap():
    assert FloorMap(DATA).quality(1.8, 0.8) == 60


def test_edges_count_as_inside():
    assert FloorMap(DATA).quality(0.0, 0.0) == 0


def test_unknown_surface_is_an_error():
    bad = dict(DATA, areas=[{'surface': 'tile', 'x': [0.0, 1.0], 'y': [0.0, 1.0]}])
    with pytest.raises(ValueError):
        FloorMap(bad)


def test_the_room_map_loads():
    path = __file__.rsplit('/drone_sim/', 1)[0] + '/drone_bringup/worlds/room_world_surfaces.yaml'
    FloorMap.load(path)


HEIGHTS = dict(DATA, areas=[
    {'surface': 'table', 'x': [0.0, 2.0], 'y': [0.0, 1.0], 'height': 0.78},
    {'surface': 'mat', 'x': [1.5, 2.5], 'y': [0.5, 1.5]},
])


def test_the_floor_has_no_height():
    assert FloorMap(HEIGHTS).height(-3.0, -3.0) == 0.0


def test_a_table_top_has_its_height():
    assert FloorMap(HEIGHTS).height(0.5, 0.5) == pytest.approx(0.78)


def test_an_area_without_height_lies_on_the_floor():
    assert FloorMap(HEIGHTS).height(2.2, 1.2) == 0.0


def test_the_later_area_also_wins_for_height():
    assert FloorMap(HEIGHTS).height(1.8, 0.8) == 0.0    # the mat, over the table


def test_a_negative_height_is_an_error():
    bad = dict(DATA, areas=[{'surface': 'table', 'x': [0.0, 1.0], 'y': [0.0, 1.0],
                             'height': -0.1}])
    with pytest.raises(ValueError):
        FloorMap(bad)


def test_the_room_tables_are_where_the_sensor_test_crosses():
    path = __file__.rsplit('/drone_sim/', 1)[0] + '/drone_bringup/worlds/room_world_surfaces.yaml'
    room = FloorMap.load(path)
    assert room.height(1.53, 0.66) == pytest.approx(0.76)  # the center large table
    assert room.height(-1.5, 2.3) == 0.0                   # the carpet lane
