# make            builds everything (enroll, yolo_detect, follow)
# make models     downloads the models and ONNX Runtime (./download_models.sh)
# make clean      deletes the executables
CXX      := g++
# -isystem: warnings from OpenCV's own headers are hidden, only ours are shown
CXXFLAGS := -O2 -Wall -Wextra -std=c++17 $(patsubst -I%,-isystem %,$(shell pkg-config --cflags opencv4))
LDLIBS   := $(shell pkg-config --libs opencv4)

# ONNX Runtime (C++), unpacked by ./download_models.sh; yolo_detect and follow use it
ORT_DIR  := third_party/onnxruntime

PROGRAMS := enroll
ifneq ($(wildcard $(ORT_DIR)/include/onnxruntime_cxx_api.h),)
PROGRAMS += yolo_detect follow
else
$(info ONNX Runtime not found in $(ORT_DIR): skipping yolo_detect and follow (run ./download_models.sh))
endif

all: $(PROGRAMS)

enroll: enroll.cpp face_common.hpp
	$(CXX) $(CXXFLAGS) $< -o $@ $(LDLIBS)

# rpath: the program finds libonnxruntime.so in third_party without LD_LIBRARY_PATH
ORT_FLAGS := -isystem $(ORT_DIR)/include
ORT_LIBS  := -L$(ORT_DIR)/lib -lonnxruntime -Wl,-rpath,'$$ORIGIN/$(ORT_DIR)/lib'

yolo_detect: yolo_detect.cpp yolo_detector.hpp
	$(CXX) $(CXXFLAGS) $(ORT_FLAGS) $< -o $@ $(LDLIBS) $(ORT_LIBS)

follow: follow.cpp face_common.hpp target_tracker.hpp yolo_detector.hpp
	$(CXX) $(CXXFLAGS) $(ORT_FLAGS) $< -o $@ $(LDLIBS) $(ORT_LIBS)

models:
	./download_models.sh

clean:
	rm -f enroll yolo_detect follow

.PHONY: all models clean
