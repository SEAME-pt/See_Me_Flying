// YOLO11 / YOLOv8 object detection: ONNX Runtime for inference, OpenCV for everything else.
//
// Run (from this folder, after ./download_models.sh and make):
//   ./yolo_detect photo.jpg                     # image -> window + out/result.jpg
//   ./yolo_detect video.mp4                     # video (Esc to quit)
//   ./yolo_detect /dev/video2                   # camera (V4L2), e.g. the FPV receiver; "2" also works
// Options after the input: --model models/yolo11n.onnx --conf 0.25 --nms 0.45 --nogui
//   camera only: --size 720x576 --fps 25 --fourcc YUYV   (defaults = FPV receiver, PAL)
//   a laptop webcam, compressed: --size 640x480 --fps 30 --fourcc MJPG
// Keys in the window: Esc/q quit, s save a snapshot to out/
#include "yolo_detector.hpp"

#include <algorithm>
#include <cstdio>
#include <filesystem>
#include <iostream>

static void draw(cv::Mat& frame, const std::vector<Detection>& dets,
                 const std::vector<std::string>& names) {
    for (const auto& d : dets) {
        cv::Scalar color((d.class_id * 67 + 80) % 256, (d.class_id * 131 + 160) % 256, (d.class_id * 29 + 60) % 256);
        cv::rectangle(frame, d.box, color, 2);
        std::string label = (d.class_id < (int)names.size() ? names[d.class_id] : std::to_string(d.class_id))
                          + cv::format(" %.2f", d.confidence);
        int base = 0;
        cv::Size ts = cv::getTextSize(label, cv::FONT_HERSHEY_SIMPLEX, 0.5, 1, &base);
        cv::Point org(d.box.x, std::max(d.box.y, ts.height + 4));
        cv::rectangle(frame, org + cv::Point(0, -ts.height - 4), org + cv::Point(ts.width, 2), color, cv::FILLED);
        cv::putText(frame, label, org + cv::Point(0, -2), cv::FONT_HERSHEY_SIMPLEX, 0.5, {255, 255, 255}, 1);
    }
}

int main(int argc, char** argv) {
    if (argc < 2) {
        std::cerr << "Usage: ./yolo_detect <image | video | camera> [options]  (see the top of yolo_detect.cpp)\n";
        return 1;
    }
    std::string input = argv[1];
    std::string model = "models/yolo11n.onnx";
    float conf = 0.25f, nms = 0.45f;
    int cam_w = 720, cam_h = 576;
    double cam_fps = 25.0;
    std::string cam_fourcc = "YUYV";
    const char* disp = std::getenv("DISPLAY");
    bool gui = disp && *disp;
    for (int i = 2; i < argc; ++i) {
        std::string a = argv[i];
        if (a == "--model" && i + 1 < argc) model = argv[++i];
        else if (a == "--size" && i + 1 < argc) std::sscanf(argv[++i], "%dx%d", &cam_w, &cam_h);
        else if (a == "--fps" && i + 1 < argc) cam_fps = std::stod(argv[++i]);
        else if (a == "--fourcc" && i + 1 < argc) cam_fourcc = argv[++i];
        else if (a == "--conf" && i + 1 < argc) conf = std::stof(argv[++i]);
        else if (a == "--nms" && i + 1 < argc) nms = std::stof(argv[++i]);
        else if (a == "--nogui") gui = false;
    }

    if (!std::filesystem::exists(model)) {
        std::cerr << "No " << model << ": run ./download_models.sh first (see README.md)\n";
        return 1;
    }
    YoloDetector yolo(model, 4);
    const auto& names = COCO_NAMES;
    std::filesystem::create_directories("out");

    std::string ext = std::filesystem::path(input).extension().string();
    bool is_image = ext == ".jpg" || ext == ".jpeg" || ext == ".png" || ext == ".bmp";

    if (is_image) {
        cv::Mat img = cv::imread(input);
        if (img.empty()) { std::cerr << "Could not read " << input << "\n"; return 1; }
        cv::TickMeter tm; tm.start();
        auto dets = yolo.detect(img, conf, nms);
        tm.stop();
        std::cout << dets.size() << " detections in " << tm.getTimeMilli() << " ms\n";
        for (const auto& d : dets)
            std::cout << "  " << names.at(d.class_id) << " " << d.confidence << " " << d.box << "\n";
        draw(img, dets, names);
        cv::imwrite("out/result.jpg", img);
        std::cout << "Saved out/result.jpg\n";
        if (gui) { cv::imshow("yolo", img); cv::waitKey(0); }
        return 0;
    }

    // Camera: "2" or "/dev/video2" (V4L2). Anything else: a video file or a stream URL.
    bool is_camera = std::all_of(input.begin(), input.end(), ::isdigit) || input.rfind("/dev/video", 0) == 0;
    cv::VideoCapture cap;
    if (is_camera) {
        int index = std::stoi(input.substr(input.find_first_of("0123456789")));
        cap.open(index, cv::CAP_V4L2);
        if (cap.isOpened()) {
            // The FPV receiver's native PAL mode (see docs/FPV_Video_Receiver_Setup_UVC_Receiver_to_ROS.md).
            // YUYV = raw (no delay, a lot of USB bandwidth); MJPG = compressed (less bandwidth).
            cam_fourcc.resize(4, ' ');
            cap.set(cv::CAP_PROP_FOURCC, cv::VideoWriter::fourcc(cam_fourcc[0], cam_fourcc[1], cam_fourcc[2], cam_fourcc[3]));
            cap.set(cv::CAP_PROP_FRAME_WIDTH, cam_w);
            cap.set(cv::CAP_PROP_FRAME_HEIGHT, cam_h);
            cap.set(cv::CAP_PROP_FPS, cam_fps);
            // Keep only the newest frame: YOLO is slower than the camera, so a queue would add delay.
            cap.set(cv::CAP_PROP_BUFFERSIZE, 1);
            int f = static_cast<int>(cap.get(cv::CAP_PROP_FOURCC));
            std::cout << "Camera /dev/video" << index << ": " << cap.get(cv::CAP_PROP_FRAME_WIDTH) << "x"
                      << cap.get(cv::CAP_PROP_FRAME_HEIGHT) << " @ " << cap.get(cv::CAP_PROP_FPS) << " fps, "
                      << char(f & 255) << char((f >> 8) & 255) << char((f >> 16) & 255) << char((f >> 24) & 255)
                      << "\n";
        }
    } else {
        cap.open(input);
    }
    if (!cap.isOpened()) {
        std::cerr << "Could not open " << input << "\n";
        if (is_camera)
            std::cerr << "  Is the device in the container (ls /dev/video*)? Is usb_cam already using it?\n";
        return 1;
    }

    cv::Mat frame;
    int n = 0, saved = 0;
    while (cap.read(frame)) {
        cv::TickMeter tm; tm.start();
        auto dets = yolo.detect(frame, conf, nms);
        tm.stop();
        draw(frame, dets, names);
        cv::putText(frame, cv::format("%.1f FPS", 1000.0 / tm.getTimeMilli()), {10, 25},
                    cv::FONT_HERSHEY_SIMPLEX, 0.8, {0, 255, 0}, 2);
        ++n;
        if (gui) {
            cv::imshow("yolo", frame);
            int key = cv::waitKey(1) & 0xFF;
            if (key == 27 || key == 'q') break;  // Esc / q
            if (key == 's') {                    // s: save a snapshot
                std::string path = cv::format("out/snapshot_%03d.jpg", saved++);
                cv::imwrite(path, frame);
                std::cout << "Saved " << path << "\n";
            }
        } else {
            if (n % 20 == 0)
                std::cout << "frame " << n << ": " << dets.size() << " detections, "
                          << tm.getTimeMilli() << " ms\n";
            if (n >= 60) break;  // headless: just a short benchmark
        }
    }
    if (!gui && !frame.empty()) {
        cv::imwrite("out/last_frame.jpg", frame);
        std::cout << "Saved out/last_frame.jpg\n";
    }
    return 0;
}
