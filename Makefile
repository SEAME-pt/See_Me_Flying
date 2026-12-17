
SCRIPTS := project/scripts
COMPOSE := docker compose
SERVICE := dev
in_ws    = $(COMPOSE) exec $(SERVICE) bash -c 'source /opt/ros/jazzy/setup.bash && cd ~/ros2_ws && $(1)'
# make sim-test LINK=false (or sim-test-sensors): fly the tests without the Wi-Fi link model
LINK ?= true
# make sim-test DRONE=brook (or sim-test-sensors): fly them with our drone's airframe
DRONE ?= x3

.DEFAULT_GOAL := help

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*## "}; {printf "  %-14s %s\n", $$1, $$2}'

# ========== dev container ==========
up: ## Write .env and start the dev container (builds the image the first time)
	@$(SCRIPTS)/make-env.sh
	$(COMPOSE) up -d

build: ## Rebuild the image (after changing project/Dockerfile)
	@$(SCRIPTS)/make-env.sh
	$(COMPOSE) build

down: ## Stop and remove the dev container (and monitoring/dashboard, if running)
	$(COMPOSE) --profile monitoring --profile dashboard down

clean-volumes: ## Stop everything and delete the volumes (Gazebo model cache, Prometheus and Grafana data)
	$(COMPOSE) --profile monitoring down -v

purge: ## DELETE all of this repo's Docker containers, volumes and images, .env, ros2 build/install/log (asks first)
	@read -rp "Delete all of this repo's Docker containers, volumes and images, .env and the ROS build? [y/N] " ok && [ "$$ok" = y ]
	-@$(COMPOSE) exec -T $(SERVICE) bash -c 'rm -rf ~/ros2_ws/build ~/ros2_ws/install ~/ros2_ws/log' 2>/dev/null
	$(COMPOSE) --profile monitoring --profile dashboard down --volumes --rmi all --remove-orphans
	rm -rf project/ros2/build project/ros2/install project/ros2/log
	rm -f .env

logs: ## Follow container logs
	$(COMPOSE) logs -f $(SERVICE)	

shell: up ## Open a bash shell in the container
	$(COMPOSE) exec $(SERVICE) bash

# ========== ROS workspace (project/ros2) ==========

ws: up ## colcon build the ROS workspace (project/ros2/src)
	$(call in_ws,colcon build)

ws-clean: up ## Delete the workspace build/, install/ and log/
	$(call in_ws,rm -rf build install log)
	
# ========== tests (results in project/logs/) ==========

test: up ## All tests (ROS + telemetry), like CI: results in project/logs/tests/
	bash $(SCRIPTS)/run_tests.sh

sim-test: ## Headless Gazebo flight test (nightly): results in project/logs/sim_flight/ [LINK=false] [DRONE=brook]
	SIM_LINK=$(LINK) SIM_DRONE=$(DRONE) bash $(SCRIPTS)/sim_flight_test.sh

sim-test-sensors: ## Headless Gazebo sensor test: results in project/logs/sim_sensors/ [LINK=false] [DRONE=brook]
	SUITE=sensors SIM_LINK=$(LINK) SIM_DRONE=$(DRONE) bash $(SCRIPTS)/sim_flight_test.sh

# ========== simulation (Gazebo) ==========

sim-keyboard: ws ## Gazebo + keyboard control (no radio: the drone starts armed)
	bash $(SCRIPTS)/sim_keyboard.sh

sim-person: ws ## Gazebo + a person walking in the room, the drone and the person each on a keyboard
	bash $(SCRIPTS)/sim_person.sh

sim-joy: ws ## Gazebo + joystick (RadioMaster Pocket over USB)
	bash $(SCRIPTS)/sim_joy.sh

CAMERA ?= free
sim-gazebo: ws ## Gazebo in this terminal, no new tabs [CAMERA=free|fpv|follow] [ARGS="..."]
	-@command -v xhost >/dev/null && xhost +local:docker >/dev/null
	$(COMPOSE) exec -e DISPLAY=$$DISPLAY $(SERVICE) bash -c 'cd ~/ros2_ws && \
		source /opt/ros/jazzy/setup.bash && source install/setup.bash && \
		ros2 launch drone_bringup sim.launch.py source:=none radio:=false camera:=$(CAMERA) $(ARGS)'

# Own ROS domain and Gazebo partition: teammates' sims on domain 6 can't mix in.
SIM_DOMAIN ?= 60
sim-dashboard: ws dashboard ## Gazebo + Foxglove dashboard [ARGS="radio:=false demo:=true"]
	-@command -v xhost >/dev/null && xhost +local:docker >/dev/null
	@echo "To join: export ROS_DOMAIN_ID=$(SIM_DOMAIN) ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST"
	$(COMPOSE) exec -e DISPLAY=$$DISPLAY -e ROS_DOMAIN_ID=$(SIM_DOMAIN) \
		-e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST -e GZ_PARTITION=dashboard_$$(hostname) \
		$(SERVICE) bash -c 'cd ~/ros2_ws && \
		source /opt/ros/jazzy/setup.bash && source install/setup.bash && \
		ros2 launch drone_bringup sim.launch.py foxglove:=true $(ARGS)'

sim-wall: ws ## Gazebo: fly forward until something gets in the way [ARGS="speed:=0.3"]
	bash $(SCRIPTS)/sim_wall.sh $(ARGS)

sim-paths: ws ## Gazebo demo flight with the planned, estimated and true path lines
	bash $(SCRIPTS)/sim_paths.sh $(ARGS)

sim-stop: ## Stop every sim process left in the container
	bash $(SCRIPTS)/stop_sim.sh

# ========== monitoring (Prometheus + Grafana, monitoring/) ==========

monitor: ## Prometheus + Grafana: the drone dashboard on http://localhost:3000
	$(COMPOSE) --profile monitoring up -d prometheus grafana
	@echo "Grafana: http://localhost:3000 (view without login; admin/admin to edit)"
	@echo "Data appears while a sim or the drone stack runs (metrics_exporter, port 9105)"

monitor-stop: ## Stop Prometheus and Grafana (their data is kept)
	$(COMPOSE) --profile monitoring rm -sf prometheus grafana

# ========== Foxglove dashboard (Lichtblick) ==========

# Recreated so a changed layout is picked up.
dashboard: ## Lichtblick on http://localhost:8080 (stack needs foxglove:=true)
	$(COMPOSE) --profile dashboard up -d --force-recreate lichtblick
	@echo "Dashboard: http://localhost:8080/?ds=foxglove-websocket&ds.url=ws://localhost:8765"

# ========== real drone (laptop on the drone's Wi-Fi) ==========

BENCH := python3 project/telemetry/msp_bench.py

# Own ROS domain, like sim-dashboard: teammates' stacks on domain 6 can't mix in.
DRONE_DOMAIN ?= 61
FLIGHTS := project/logs/measurements/flights
# Wi-Fi power saving drops the drone link for 0.3-2 s at a time (Dec 4); a reboot
# turns it back on. drone.launch.py prints this in red after the start-up text.
WIFI_POWER_SAVE_CHECK = for i in $$(iw dev 2>/dev/null | awk '/Interface/ {print $$2}'); do \
	iw dev $$i get power_save 2>/dev/null | grep -q ': on' && \
	echo "WARNING: Wi-Fi power saving is on ($$i), it drops the drone link. Off: sudo iw dev $$i set power_save off"; \
	done; true
# Ctrl-C stops the launch; the trap keeps this recipe alive to hand the bag to
# upload_bags.sh, which runs on in the background until the Pi is reachable.
drone: ws monitor dashboard ## The drone: fc_bridge + FPV video + Grafana + Lichtblick + a bag, uploaded after [ARGS="rc_override:=true"] [CAMERA_DEVICE=/dev/videoN] [UPLOAD=0]
	@echo "Grafana: http://localhost:3000   Lichtblick: http://localhost:8080/?ds=foxglove-websocket&ds.url=ws://localhost:8765"
	@echo "Bags: $(FLIGHTS)/"
	@echo "To join (make shell): export ROS_DOMAIN_ID=$(DRONE_DOMAIN) ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST"
	@start="$$(date '+%F %T')"; trap true INT; \
	$(COMPOSE) exec -e ROS_DOMAIN_ID=$(DRONE_DOMAIN) -e ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST \
		-e DRONE_WARNING="$$($(WIFI_POWER_SAVE_CHECK))" \
		$(if $(CAMERA_DEVICE),-e CAMERA_DEVICE=$(CAMERA_DEVICE)) \
		$(SERVICE) bash -c 'cd ~/ros2_ws && \
		source /opt/ros/jazzy/setup.bash && source install/setup.bash && \
		ros2 launch drone_bringup drone.launch.py $(ARGS)'; \
	if [ "$(UPLOAD)" != 0 ]; then \
		nohup setsid -f bash $(SCRIPTS)/upload_bags.sh --wait --since "$$start" >> $(FLIGHTS)/upload.log 2>&1 < /dev/null; \
		echo "Uploading the bag to the Blackbox dashboard in the background (log: $(FLIGHTS)/upload.log)"; \
	fi

upload-bags: ## Upload bags not sent yet to the Blackbox dashboard on the Pi [BAGS="project/logs/measurements/flights/<folder> ..."]
	bash $(SCRIPTS)/upload_bags.sh $(BAGS)

bench: ## Full MSP bench, PROPS OFF: make bench NOTE="where, setup" [ARGS="--serial /dev/ttyUSB0"]
	@test -n "$(NOTE)" || { echo 'Say the conditions: make bench NOTE="bench, Pi USB bridge, radio off"'; exit 2; }
	$(BENCH) --logbook "$(NOTE)" $(ARGS)

wifi-rtt: ## Wi-Fi round trip to the FC: make wifi-rtt NOTE="where, ESP mode" [ARGS="--rtt-count 1000"]
	@test -n "$(NOTE)" || { echo 'Say the conditions: make wifi-rtt NOTE="bench, AP mode, radio on"'; exit 2; }
	$(BENCH) --logbook "$(NOTE)" --logbook-name wifi_rtt --skip sensors,load \
		--rtt-commands API_VERSION --rtt-count 200 --rtt-interval 0.05 --timeout 2 $(ARGS)

bench-mtf: ## MTF-02P at rest, PROPS OFF: make bench-mtf HEIGHT=100 SURFACE=carpet [SECONDS=60] [NOTE=...] [ARGS=...]
	@test -n "$(HEIGHT)" && test -n "$(SURFACE)" || { echo 'Give the measured height (cm, sensor to surface) and the surface: make bench-mtf HEIGHT=100 SURFACE=carpet'; exit 2; }
	python3 project/telemetry/mtf_still.py --height-cm "$(HEIGHT)" --surface "$(SURFACE)" \
		--seconds "$(or $(SECONDS),60)" --note "$(NOTE)" $(ARGS)

bench-mtf-summary: ## Every kept MTF-02P rest run, grouped by surface and height
	python3 project/telemetry/mtf_still.py --summary

capture: ## Record MSP replies for the tests: make capture STATE=flat_still [ARGS="--serial /dev/ttyUSB0"]
	@test -n "$(STATE)" || { echo 'Say the drone state: make capture STATE=flat_still (or tilted, radio_off, flow_moving)'; exit 2; }
	$(BENCH) --capture "$(STATE)" $(ARGS)

# INAV bench runs, PROPS OFF. Interactive: they say what to do with the radio.
# Results in project/logs/measurements/. INSTALL=<path> uses another build in the container.
bench-rc: up ## INAV bench, unarmed: ROS sticks through MSP RC OVERRIDE [INSTALL=...]
	bash $(SCRIPTS)/bench_rc_override.sh

bench-armed: up ## INAV bench, ARMED, PROPS OFF: ROS drives the motors [INSTALL=...]
	bash $(SCRIPTS)/bench_rc_armed.sh

motor-music: up ## PROPS OFF: make motor-music MODE=calibrate | MODE=play SONG=f.rtttl [ARGS=...] [MAP=...]
	@case "$(MODE)" in calibrate) ;; play) test -f "$(SONG)" || { echo 'MODE=play needs SONG=path/song.rtttl'; exit 2; } ;; \
		*) echo 'Say MODE=calibrate or MODE=play SONG=path/song.rtttl'; exit 2 ;; esac
	bash $(SCRIPTS)/motor_music/sing.sh $(MODE) $(if $(filter play,$(MODE)),"$(SONG)") $(ARGS)

thrust-ramp: up ## PROPS ON, TETHERED, ALTHOLD off SA: find the hover throttle [ARGS="--start 1150 --max 1450"]
	bash $(SCRIPTS)/thrust_ramp.sh $(ARGS)

.PHONY: help up build down clean-volumes logs shell ws ws-clean test sim-test \
	sim-keyboard sim-person sim-joy purge sim-gazebo sim-dashboard sim-wall sim-stop monitor monitor-stop dashboard \
	drone upload-bags bench wifi-rtt capture bench-mtf bench-mtf-summary \
	bench-rc bench-armed motor-music thrust-ramp
