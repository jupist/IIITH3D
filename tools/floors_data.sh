#!/bin/bash
# floor drawings already extracted (floors_all.sh) -> public/data
set -e; cd "$(dirname "$0")"; P=.venv/bin/python
$P export_floors.py; $P tidy_world.py; $P build_hostel.py | tail -1; $P furnish.py; $P navjeevan.py; $P jagruti.py; $P street.py; $P west.py; $P yards.py; $P door_rooms.py; $P crowns.py
