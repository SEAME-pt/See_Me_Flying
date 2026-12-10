// YOLO11 / YOLOv8 detector: ONNX Runtime for inference, OpenCV for the rest.
// Shared by yolo_detect and follow.
#pragma once

#include <onnxruntime_cxx_api.h>
#include <opencv2/opencv.hpp>
#include <opencv2/dnn.hpp>   // only for blobFromImage and NMSBoxes

#include <algorithm>
#include <array>
#include <memory>
#include <string>
#include <vector>

const int PERSON_CLASS = 0;   // "person" in COCO_NAMES

struct Detection {
    int class_id;
    float confidence;
    cv::Rect box;
};

class YoloDetector {
public:
    // threads = 0 lets ONNX Runtime pick (one per physical core)
    explicit YoloDetector(const std::string& model_path, int threads = 0)
        : env_(ORT_LOGGING_LEVEL_WARNING, "yolo") {
        Ort::SessionOptions opts;
        if (threads > 0) opts.SetIntraOpNumThreads(threads);
        opts.SetGraphOptimizationLevel(GraphOptimizationLevel::ORT_ENABLE_ALL);
        session_ = std::make_unique<Ort::Session>(env_, model_path.c_str(), opts);

        Ort::AllocatorWithDefaultOptions alloc;
        input_name_ = session_->GetInputNameAllocated(0, alloc).get();
        output_name_ = session_->GetOutputNameAllocated(0, alloc).get();
        auto shape = session_->GetInputTypeInfo(0).GetTensorTypeAndShapeInfo().GetShape();
        input_size_ = shape.size() == 4 && shape[3] > 0 ? static_cast<int>(shape[3]) : 640;
    }

    int input_size() const { return input_size_; }

    std::vector<Detection> detect(const cv::Mat& frame, float conf_thr, float nms_thr) {
        // 1) Pad to a square (keeps the aspect ratio), then resize to the model's input size.
        int side = std::max(frame.cols, frame.rows);
        cv::Mat square = cv::Mat::zeros(side, side, CV_8UC3);
        frame.copyTo(square(cv::Rect(0, 0, frame.cols, frame.rows)));
        float scale = static_cast<float>(side) / input_size_;

        // 2) BGR uint8 HWC -> RGB float [0,1] NCHW (1x3x640x640).
        cv::Mat blob = cv::dnn::blobFromImage(square, 1.0 / 255.0, cv::Size(input_size_, input_size_),
                                              cv::Scalar(), /*swapRB=*/true, /*crop=*/false);

        // 3) Run the network.
        std::array<int64_t, 4> in_shape{1, 3, input_size_, input_size_};
        auto mem = Ort::MemoryInfo::CreateCpu(OrtArenaAllocator, OrtMemTypeDefault);
        Ort::Value input = Ort::Value::CreateTensor<float>(mem, blob.ptr<float>(), blob.total(),
                                                           in_shape.data(), in_shape.size());
        const char* in_names[] = {input_name_.c_str()};
        const char* out_names[] = {output_name_.c_str()};
        auto outputs = session_->Run(Ort::RunOptions{nullptr}, in_names, &input, 1, out_names, 1);

        // 4) Output is 1 x (4 + classes) x anchors, e.g. 1x84x8400:
        //    per anchor (column): cx, cy, w, h, then one score per class.
        auto out_shape = outputs[0].GetTensorTypeAndShapeInfo().GetShape();
        const int rows = static_cast<int>(out_shape[1]);
        const int anchors = static_cast<int>(out_shape[2]);
        cv::Mat preds(rows, anchors, CV_32F, outputs[0].GetTensorMutableData<float>());
        preds = preds.t();  // anchors x 84: one row per candidate box

        std::vector<cv::Rect> boxes;
        std::vector<float> scores;
        std::vector<int> ids;
        for (int i = 0; i < preds.rows; ++i) {
            const float* r = preds.ptr<float>(i);
            cv::Mat cls(1, rows - 4, CV_32F, const_cast<float*>(r + 4));
            cv::Point best;
            double score;
            cv::minMaxLoc(cls, nullptr, &score, nullptr, &best);
            if (score < conf_thr) continue;
            float cx = r[0] * scale, cy = r[1] * scale, w = r[2] * scale, h = r[3] * scale;
            boxes.emplace_back(int(cx - w / 2), int(cy - h / 2), int(w), int(h));
            scores.push_back(static_cast<float>(score));
            ids.push_back(best.x);
        }

        // 5) Non-Maximum Suppression: drop overlapping boxes of the same object.
        std::vector<int> keep;
        cv::dnn::NMSBoxes(boxes, scores, conf_thr, nms_thr, keep);
        std::vector<Detection> dets;
        cv::Rect bounds(0, 0, frame.cols, frame.rows);
        for (int k : keep) dets.push_back({ids[k], scores[k], boxes[k] & bounds});
        return dets;
    }

private:
    Ort::Env env_;
    std::unique_ptr<Ort::Session> session_;
    std::string input_name_, output_name_;
    int input_size_ = 640;
};

// The 80 COCO classes the YOLO models are trained on, in output order (0 = person).
inline const std::vector<std::string> COCO_NAMES = {
    "person", "bicycle", "car", "motorbike", "aeroplane", "bus", "train", "truck", "boat",
    "traffic light", "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat",
    "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack",
    "umbrella", "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard", "sports ball",
    "kite", "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket",
    "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple",
    "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair",
    "sofa", "pottedplant", "bed", "diningtable", "toilet", "tvmonitor", "laptop", "mouse",
    "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink", "refrigerator",
    "book", "clock", "vase", "scissors", "teddy bear", "hair drier", "toothbrush"
};
