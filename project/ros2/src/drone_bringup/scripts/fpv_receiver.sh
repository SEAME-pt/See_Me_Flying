#!/usr/bin/env bash
# The FPV receiver (USB, UVC) as /image_raw, whenever it is plugged in.
#
# Started by drone.launch.py. Waits for the receiver, runs usb_cam on it, and
# when it is unplugged stops usb_cam and waits again: plugging it in late, or
# re-plugging it, brings the video back without restarting the session.
#
#   fpv_receiver.sh [device]   device: a fixed /dev/videoN (CAMERA_DEVICE);
#                              empty or auto: the device named "USB Video"
#
# Settings from docs/FPV_Video_Receiver_Setup_UVC_Receiver_to_ROS.md. yuyv2rgb:
# rgb8 frames, which fpv_republish compresses. Raw transport only: the
# compressedDepth plugin errors on every colour frame once the bag subscribes.

FIXED=${1:-auto}
RECEIVER='USB Video'   # what it calls itself (the laptop's webcam: Integrated Camera)

find_receiver() {
    if [ "$FIXED" != auto ]; then
        [ -e "$FIXED" ] && echo "$FIXED"
        return
    fi
    # Its /dev/videoN changes with the USB port and plug order; index 1 is metadata.
    for node in /sys/class/video4linux/video*; do
        [ "$(cat "$node/index" 2>/dev/null)" = 0 ] || continue
        case "$(cat "$node/name" 2>/dev/null)" in
            "$RECEIVER"*) echo "/dev/${node##*/}"; return ;;
        esac
    done
}

cam=
trap '[ -n "$cam" ] && kill -INT "$cam" 2>/dev/null; wait; exit 0' INT TERM

waiting=
while true; do
    dev=$(find_receiver)
    if [ -z "$dev" ]; then
        [ -z "$waiting" ] && echo "No FPV receiver ($FIXED): waiting for it, plug it in any time"
        waiting=1
        sleep 2
        continue
    fi
    waiting=
    echo "FPV receiver at $dev: video on"
    ros2 run usb_cam usb_cam_node_exe --ros-args \
        -p video_device:="$dev" -p image_width:=720 -p image_height:=576 \
        -p pixel_format:=yuyv2rgb -p framerate:=25.0 \
        -p "image_raw.enable_pub_plugins:=[image_transport/raw]" &
    cam=$!
    # usb_cam does not always exit when its device goes away: watch for it.
    while kill -0 "$cam" 2>/dev/null && [ -e "$dev" ]; do
        sleep 1
    done
    kill -INT "$cam" 2>/dev/null
    wait "$cam" 2>/dev/null
    cam=
    if [ -e "$dev" ]; then
        # Busy (perception.launch.py opens the same device) or failed: try again.
        echo "usb_cam stopped on $dev: retrying in 5 s"
        sleep 5
    else
        echo "FPV receiver gone ($dev): video off until it is back"
        sleep 2
    fi
done
