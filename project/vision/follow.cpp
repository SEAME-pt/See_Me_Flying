// Recognise a person by the face, then follow them by the body.
//
//   RECOGNISING  YuNet + SFace look for an enrolled face. YOLO is off. Every face on
//        |       screen shows its name and cosine: use it to check the enrolment and
//        |       choose the threshold. When a face is recognised in several frames in a
//        |       row, YOLO runs once to find the body around that face, and the program
//        v       locks on it.
//   FOLLOWING    Only YOLO + the tracker run: the target is followed by its body,
//        |       also when it turns its back. Face recognition is off, saving its cost.
//        |       If the target walks behind someone, the program waits up to --hidden
//        |       seconds for it to come out, then checks its face once it is visible,
//        |       to make sure it is still the same person (not someone with similar clothes).
//        |       If the target is missing for longer than --lost seconds (--hidden when
//        |       behind someone), or the face check fails:
//        +-----> back to RECOGNISING.
//
// Region of interest (ROI): while following, YOLO looks only at a square around the
// target instead of the whole frame. The YOLO model has a fixed input (320x320): on the
// whole 640x480 frame the image is shrunk to half, so a far person 40 px tall becomes
// 20 px, too small to detect. On a crop around the target nothing is shrunk, so the
// 320 model sees far people like the 640 model does, for the 320's cost.
// The whole frame is used when the target is close (the ROI would be about the whole
// frame anyway) and while recognising. While the target is missing or hidden, the ROI
// stays around where it should be and grows, 1 target size per second: going back to
// the whole frame would shrink a far target again, too small to be found. People coming
// close to the target enter the ROI, so the hidden logic still sees them.
//
// Usage: ./follow [camera | video] [threshold] [options]
//   camera: a number (0 = laptop webcam, 2 = FPV receiver); default 0. Or a video file.
//   threshold: SFace cosine threshold (same as --threshold)
//   --name NAME        follow only this person (default: the first enrolled person recognised)
//   --threshold T      SFace cosine threshold (default 0.363)
//   --yolo FILE        YOLO model (default models/yolo11n_320.onnx)
//   --lost S           seconds without the target before giving up (default 1.0)
//   --hidden S         the same, when the target is behind another person (default 3.0)
//   --roi-margin M     space around the target in the ROI, in target sizes (default 1.0)
//   --roi-min PX       smallest ROI side (default: the YOLO input, 320). Smaller enlarges
//                      the crop: far people look bigger to YOLO, but blurrier
//   --no-roi           always the whole frame (to compare)
//   --gallery FILE     gallery to use (default gallery.yml)
//   --nogui            no window: print what happens (for tests on recorded videos)
// Keys: ESC quits, r unlocks (back to recognising).
#include "face_common.hpp"
#include "target_tracker.hpp"
#include "yolo_detector.hpp"

#include <cctype>
#include <filesystem>

enum class Mode { Recognising, Following };

// What YuNet + SFace found for one face
struct NamedFace
{
    cv::Rect box;
    std::string name;   // "Unknown" when below the threshold
    double cosine;
};

// Time spent per mode, to show what turning SFace off saves
struct ModeStats
{
    int frames = 0;
    double ms = 0;
    double avg() const { return frames ? ms / frames : 0; }
};

static std::vector<NamedFace> recognise_faces(cv::Ptr<cv::FaceDetectorYN>& detector,
                                              cv::Ptr<cv::FaceRecognizerSF>& recognizer,
                                              const std::vector<Person>& people,
                                              const cv::Mat& frame, double threshold)
{
    std::vector<NamedFace> found;
    cv::Mat faces = detect_faces(detector, frame);
    for (int i = 0; i < faces.rows; i++)
    {
        cv::Mat feature = extract_feature(recognizer, frame, faces.row(i));
        NamedFace f{face_box(faces.row(i)), "Unknown", -1.0};
        for (const auto& person : people)
            for (const auto& known : person.features)
            {
                double cos = recognizer->match(feature, known, cv::FaceRecognizerSF::FR_COSINE);
                if (cos > f.cosine)
                {
                    f.cosine = cos;
                    f.name = person.name;
                }
            }
        if (f.cosine < threshold)
            f.name = "Unknown";
        found.push_back(f);
    }
    return found;
}

// The body (YOLO person box) that belongs to a face: the face centre is inside it,
// in its upper two thirds (close to the camera, where faces are recognisable, YOLO
// often sees only the upper body, so the face is not at the very top).
// With several candidates, the narrowest one (the closest fit).
static int body_of_face(const std::vector<cv::Rect>& bodies, const cv::Rect& face)
{
    const cv::Point c(face.x + face.width / 2, face.y + face.height / 2);
    int best = -1;
    for (size_t i = 0; i < bodies.size(); i++)
    {
        const cv::Rect& b = bodies[i];
        if (!b.contains(c) || c.y > b.y + b.height * 2 / 3)
            continue;
        if (best < 0 || b.width < bodies[best].width)
            best = int(i);
    }
    return best;
}

// Face check after the target was hidden: is the face on the target's body still the
// locked person? Looks only in the upper part of the body box (a small ROI, so YuNet is
// cheap). A face too small to judge, or no face (back turned), gives NoFace: try later.
enum class FaceCheck { NoFace, Same, Different };

static FaceCheck check_face(cv::Ptr<cv::FaceDetectorYN>& detector, cv::Ptr<cv::FaceRecognizerSF>& recognizer,
                            const Person& person, const cv::Mat& frame, const cv::Rect& body,
                            double threshold, double& cosine)
{
    const int pad = body.width / 5;
    cv::Rect roi(body.x - pad, body.y - pad, body.width + 2 * pad, body.height * 2 / 3 + pad);
    roi &= cv::Rect(0, 0, frame.cols, frame.rows);
    if (roi.width < 40 || roi.height < 40)
        return FaceCheck::NoFace;

    const cv::Mat crop = frame(roi);
    cv::Mat faces = detect_faces(detector, crop);
    int best = -1;
    for (int i = 0; i < faces.rows; i++)   // the biggest face in the ROI
        if (best < 0 || faces.at<float>(i, 2) > faces.at<float>(best, 2))
            best = i;
    if (best < 0 || faces.at<float>(best, 2) < 30)
        return FaceCheck::NoFace;

    cv::Mat feature = extract_feature(recognizer, crop, faces.row(best));
    cosine = -1;
    for (const auto& known : person.features)
        cosine = std::max(cosine, recognizer->match(feature, known, cv::FaceRecognizerSF::FR_COSINE));
    return cosine >= threshold ? FaceCheck::Same : FaceCheck::Different;
}

static std::vector<cv::Rect> people_boxes(YoloDetector& yolo, const cv::Mat& frame)
{
    std::vector<cv::Rect> boxes;
    for (const auto& d : yolo.detect(frame, 0.4f, 0.5f))
        if (d.class_id == PERSON_CLASS)
            boxes.push_back(d.box);
    return boxes;
}

// The same, only inside 'roi'. The boxes come back in frame coordinates. A box touching
// a side of the ROI (that is not also a side of the frame) is a person cut in half: dropped,
// its clothes would be wrong.
static std::vector<cv::Rect> people_boxes_in(YoloDetector& yolo, const cv::Mat& frame, const cv::Rect& roi)
{
    std::vector<cv::Rect> boxes;
    const int edge = 2;
    for (cv::Rect b : people_boxes(yolo, frame(roi)))
    {
        const bool cut = (b.x <= edge && roi.x > 0) || (b.y <= edge && roi.y > 0) ||
                         (b.x + b.width >= roi.width - edge && roi.x + roi.width < frame.cols) ||
                         (b.y + b.height >= roi.height - edge && roi.y + roi.height < frame.rows);
        if (!cut)
            boxes.push_back(b + roi.tl());
    }
    return boxes;
}

// Square around the target: the target plus 'margin' target sizes on each side, never
// smaller than 'min_side' (the YOLO input: the crop is never enlarged), moved (not cut) to stay
// inside the frame. Empty when it would be about as big as the frame: no gain then.
static cv::Rect roi_around(const cv::Rect& target, const cv::Size& frame, int min_side, double margin)
{
    const int size = std::max(target.width, target.height);
    int side = std::max(min_side, int(size * (1 + 2 * margin)));
    if (side >= std::min(frame.width, frame.height) * 9 / 10)
        return cv::Rect();
    const cv::Point c(target.x + target.width / 2, target.y + target.height / 2);
    int x = std::clamp(c.x - side / 2, 0, frame.width - side);
    int y = std::clamp(c.y - side / 2, 0, frame.height - side);
    return cv::Rect(x, y, side, side);
}

// One event in the terminal: the time and what happened, then one detail per line,
// then an empty line, so the events are easy to tell apart:
//   [  0.12 s]  LOCKED  Matheus
//               cosine          0.86
//               face recognition off, following with YOLO
static void event(double t_s, const std::string& what, const std::vector<std::string>& details)
{
    std::cout << cv::format("[%6.2f s]  ", t_s) << what << "\n";
    for (const auto& d : details)
        std::cout << "            " << d << "\n";   // under the event name
    std::cout << std::endl;
}

// "name    value": the names padded to one width, so the values line up
static std::string field(const std::string& name, const std::string& value)
{
    return cv::format("%-15s ", name.c_str()) + value;
}

static void label(cv::Mat& img, const std::string& text, cv::Point org, const cv::Scalar& color)
{
    cv::putText(img, text, cv::Point(org.x, std::max(18, org.y)), cv::FONT_HERSHEY_SIMPLEX, 0.6, color, 2);
}

int main(int argc, char** argv)
{
    std::string input = "0", target_name, yolo_model = "models/yolo11n_320.onnx", gallery = GALLERY_FILE;
    double threshold = COSINE_THRESHOLD, lost_after_s = 1.0, hidden_after_s = 3.0;
    const int check_every = 3;      // face check pending: try every 3rd frame
    const int checks_to_reject = 2; // a different face this many checks in a row: wrong person
    const int confirm_frames = 3;   // recognised this many frames in a row before locking
    bool gui = true;
    double roi_margin = 1.0;
    bool use_roi = true;
    int roi_min = 0;   // 0: the YOLO input size
    int positional = 0;   // 1st: camera or video, 2nd: threshold
    for (int i = 1; i < argc; i++)
    {
        std::string a = argv[i];
        if (a == "--name" && i + 1 < argc) target_name = argv[++i];
        else if (a == "--threshold" && i + 1 < argc) threshold = std::stod(argv[++i]);
        else if (a == "--yolo" && i + 1 < argc) yolo_model = argv[++i];
        else if (a == "--lost" && i + 1 < argc) lost_after_s = std::stod(argv[++i]);
        else if (a == "--hidden" && i + 1 < argc) hidden_after_s = std::stod(argv[++i]);
        else if (a == "--gallery" && i + 1 < argc) gallery = argv[++i];
        else if (a == "--nogui") gui = false;
        else if (a == "--roi-margin" && i + 1 < argc) roi_margin = std::stod(argv[++i]);
        else if (a == "--no-roi") use_roi = false;
        else if (a == "--roi-min" && i + 1 < argc) roi_min = std::stoi(argv[++i]);
        else if (a.rfind("--", 0) != 0 && positional == 0) { input = a; positional++; }
        else if (a.rfind("--", 0) != 0 && positional == 1) { threshold = std::stod(a); positional++; }
        else
        {
            std::cerr << "Unexpected argument " << a << " (see the top of follow.cpp)" << std::endl;
            return 1;
        }
    }

    cv::Ptr<cv::FaceDetectorYN> detector;
    cv::Ptr<cv::FaceRecognizerSF> recognizer;
    if (!load_models(detector, recognizer))
        return 1;
    if (!std::filesystem::exists(yolo_model))
    {
        std::cerr << "No " << yolo_model << ": run ./download_models.sh first (see README.md)" << std::endl;
        return 1;
    }
    YoloDetector yolo(yolo_model);

    const std::vector<Person> people = load_gallery(gallery);
    if (people.empty())
    {
        std::cerr << "Empty gallery: enrol someone with ./enroll <name>" << std::endl;
        return 1;
    }
    bool name_known = target_name.empty();
    for (const auto& p : people)
        name_known |= p.name == target_name;
    if (!name_known)
    {
        std::cerr << "'" << target_name << "' is not in " << gallery << std::endl;
        return 1;
    }

    // A number is a camera; anything else is a video file
    const bool is_camera = std::all_of(input.begin(), input.end(), ::isdigit);
    cv::VideoCapture cap;
    if (is_camera)
    {
        if (!open_camera(cap, std::stoi(input)))
            return 1;
        cap.set(cv::CAP_PROP_BUFFERSIZE, 1);   // newest frame only: no delay piling up
    }
    else if (!cap.open(input))
    {
        std::cerr << "Could not open " << input << std::endl;
        return 1;
    }
    // Time between frames: the real clock for a camera, the video's own rate for a file
    const double video_dt = is_camera ? 0 : 1.0 / std::max(1.0, cap.get(cv::CAP_PROP_FPS));

    const std::string roi_text = use_roi ? cv::format("on (smallest side %d px, margin %.1f)",
                                                      roi_min > 0 ? roi_min : yolo.input_size(), roi_margin)
                                         : "off (whole frame)";
    std::cout << "\nFOLLOW\n"
              << "  " << field("Looking for", target_name.empty() ? "any enrolled person" : target_name) << "\n"
              << "  " << field("Face threshold", cv::format("%.3f", threshold)) << "\n"
              << "  " << field("YOLO model", yolo_model + cv::format(" (%dx%d)", yolo.input_size(), yolo.input_size()))
              << "\n"
              << "  " << field("ROI", roi_text) << "\n"
              << "  " << field("Gives up after", cv::format("%.1f s missing, %.1f s behind someone", lost_after_s,
                                                           hidden_after_s))
              << "\n"
              << "  " << field("Keys", "ESC quits, r unlocks") << "\n"
              << std::endl;

    Mode mode = Mode::Recognising;
    TargetTracker tracker;
    std::string locked_name;
    const Person* locked_person = nullptr;
    bool check_pending = false;   // the target came out from behind someone: check its face
    int check_wait = 0, different_faces = 0;
    bool was_hidden = false;
    std::string streak_name;   // same name recognised in consecutive frames
    int streak = 0;
    ModeStats stats[2];
    ModeStats roi_stats, full_stats;   // following frames, on the ROI and on the whole frame
    cv::TickMeter clock;
    clock.start();
    double last_s = 0, video_s = 0;
    cv::Mat frame;
    int frame_no = 0;

    while (cap.read(frame))
    {
        frame_no++;
        double dt;
        if (is_camera)
        {
            clock.stop();
            double now = clock.getTimeSec();
            clock.start();
            dt = now - last_s;
            last_s = now;
        }
        else
        {
            dt = video_dt;
            video_s += dt;
        }
        const double t_s = is_camera ? last_s : video_s;

        cv::TickMeter work;
        work.start();
        const Mode mode_this_frame = mode;
        cv::Mat shown = frame.clone();

        if (mode == Mode::Recognising)
        {
            std::vector<NamedFace> faces = recognise_faces(detector, recognizer, people, frame, threshold);

            // The best recognised face of someone we may follow
            const NamedFace* candidate = nullptr;
            for (const auto& f : faces)
            {
                const bool wanted = f.name != "Unknown" && (target_name.empty() || f.name == target_name);
                if (wanted && (!candidate || f.cosine > candidate->cosine))
                    candidate = &f;
                const cv::Scalar color = f.name == "Unknown" ? cv::Scalar(0, 0, 255) : cv::Scalar(0, 255, 0);
                cv::rectangle(shown, f.box, color, 2);
                label(shown, f.name + cv::format(" %.2f", f.cosine), {f.box.x, f.box.y - 8}, color);
            }

            if (candidate && candidate->name == streak_name)
                streak++;
            else
            {
                streak = candidate ? 1 : 0;
                streak_name = candidate ? candidate->name : "";
            }

            if (candidate && streak >= confirm_frames)
            {
                // Recognised: YOLO runs once to find the body of that face
                std::vector<cv::Rect> bodies = people_boxes(yolo, frame);
                int body = body_of_face(bodies, candidate->box);
                if (body >= 0)
                {
                    tracker.start(bodies[body], frame);
                    mode = Mode::Following;
                    locked_name = candidate->name;
                    for (const auto& p : people)
                        if (p.name == locked_name)
                            locked_person = &p;
                    streak = 0;
                    check_pending = was_hidden = false;
                    event(t_s, "LOCKED  " + locked_name,
                          {field("cosine", cv::format("%.2f", candidate->cosine)),
                           "face recognition off, following with YOLO"});
                }
            }
            label(shown, target_name.empty() ? "RECOGNISING" : "RECOGNISING: looking for " + target_name,
                  {10, 25}, {0, 255, 255});
        }
        else
        {
            // Around the target's (predicted) box; wider the longer it is missing
            cv::Rect roi;
            if (use_roi)
                roi = roi_around(tracker.box(), frame.size(), roi_min > 0 ? roi_min : yolo.input_size(),
                                 roi_margin + tracker.seconds_missing());
            cv::TickMeter yolo_time;
            yolo_time.start();
            std::vector<cv::Rect> bodies = roi.empty() ? people_boxes(yolo, frame) : people_boxes_in(yolo, frame, roi);
            yolo_time.stop();
            ModeStats& ys = roi.empty() ? full_stats : roi_stats;
            ys.frames++;
            ys.ms += yolo_time.getTimeMilli();
            if (!roi.empty())
                cv::rectangle(shown, roi, cv::Scalar(255, 128, 0), 1);   // the ROI, blue

            const bool found = tracker.update(bodies, frame, dt);
            for (const auto& b : bodies)
                cv::rectangle(shown, b, cv::Scalar(160, 160, 160), 1);   // everyone else, thin grey

            const cv::Rect t = tracker.box();
            if (tracker.occluded() && !was_hidden)
                event(t_s, "HIDDEN  " + locked_name,
                      {"behind someone", field("waiting up to", cv::format("%.1f s", hidden_after_s))});
            was_hidden = tracker.occluded();
            if (tracker.after_occlusion())
            {
                event(t_s, "BACK    " + locked_name,
                      {field("clothes", cv::format("%.2f", tracker.appearance())), "checking the face"});
                check_pending = true;
                check_wait = different_faces = 0;
            }

            // Face check, only while pending and only every few frames: still almost free
            bool wrong_person = false;
            if (found && check_pending && check_wait-- <= 0)
            {
                check_wait = check_every - 1;
                double cosine = 0;
                const FaceCheck r = check_face(detector, recognizer, *locked_person, frame, t, threshold, cosine);
                if (r == FaceCheck::Same)
                {
                    check_pending = false;
                    event(t_s, "FACE OK " + locked_name,
                          {field("cosine", cv::format("%.2f", cosine)), "still the same person"});
                }
                else if (r == FaceCheck::Different && ++different_faces >= checks_to_reject)
                {
                    wrong_person = true;
                    event(t_s, "WRONG PERSON",
                          {"the face is not " + locked_name, field("cosine", cv::format("%.2f", cosine)),
                           "face recognition back on"});
                }
            }

            if (found)
            {
                const cv::Scalar color = check_pending ? cv::Scalar(0, 200, 255) : cv::Scalar(0, 255, 0);
                cv::rectangle(shown, t, color, 3);
                label(shown, locked_name + cv::format(" (clothes %.2f)", tracker.appearance()) +
                                 (check_pending ? " face check..." : ""),
                      {t.x, t.y - 8}, color);
                // Where the target is in the image: what a controller would use later
                const double offset_x = (t.x + t.width / 2.0) / frame.cols * 2 - 1;   // -1 left .. +1 right
                label(shown, cv::format("offset %+.2f  height %.0f%%", offset_x, 100.0 * t.height / frame.rows),
                      {10, frame.rows - 12}, {255, 255, 255});
            }
            else
            {
                cv::rectangle(shown, t, cv::Scalar(0, 165, 255), 2);
                label(shown, cv::format("%s %s %.1f s", locked_name.c_str(),
                                        tracker.occluded() ? "hidden" : "missing", tracker.seconds_missing()),
                      {t.x, t.y - 8}, {0, 165, 255});
            }

            const double give_up_s = tracker.occluded() ? hidden_after_s : lost_after_s;
            if (tracker.seconds_missing() > give_up_s)
                event(t_s, "LOST    " + locked_name,
                      {field("missing for", cv::format("%.1f s%s", tracker.seconds_missing(),
                                                        tracker.occluded() ? " (behind someone)" : "")),
                       "face recognition back on"});
            if (tracker.seconds_missing() > give_up_s || wrong_person)
            {
                mode = Mode::Recognising;
                locked_name.clear();
            }
            label(shown, "FOLLOWING " + locked_name + " (face recognition off)", {10, 25}, {0, 255, 0});
        }

        work.stop();
        ModeStats& s = stats[mode_this_frame == Mode::Following];
        s.frames++;
        s.ms += work.getTimeMilli();
        label(shown, cv::format("%.1f ms", work.getTimeMilli()), {frame.cols - 110, 25}, {255, 255, 255});

        if (gui)
        {
            cv::imshow("Follow", shown);
            int key = cv::waitKey(1) & 0xFF;
            if (key == 27)
                break;
            if (key == 'r' && mode == Mode::Following)
            {
                event(t_s, "UNLOCKED " + locked_name, {"by hand (r)", "face recognition back on"});
                mode = Mode::Recognising;
                locked_name.clear();
            }
        }
    }

    auto row = [](const std::string& name, const ModeStats& st) {
        return "  " + field(name, cv::format("%5d frames   %5.1f ms each", st.frames, st.avg()));
    };
    auto sub_row = [](const std::string& name, const ModeStats& st) {   // indented 2 more, same columns
        return "    " + cv::format("%-13s ", name.c_str()) +
               cv::format("%5d frames   %5.1f ms each", st.frames, st.avg());
    };
    std::cout << "SUMMARY\n"
              << "  " << field("Frames", cv::format("%5d", frame_no)) << "\n"
              << row("Recognising", stats[0]) << "\n"
              << row("Following", stats[1]) << "\n"
              << "\n"
              << "  YOLO while following\n"
              << sub_row("on the ROI", roi_stats) << "\n"
              << sub_row("whole frame", full_stats) << "\n"
              << std::endl;
    return 0;
}
