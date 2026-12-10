// Follows ONE person from frame to frame, using the person boxes YOLO finds.
//
// Every frame it predicts where the target went (constant velocity), then picks,
// among YOLO's people, the box that best matches both:
//   - position: overlap (IoU) with the prediction, or a centre close to it;
//   - appearance: the colours of the torso (clothes), so a turned back still matches
//     and a different person crossing the target is not taken for it.
// The clothes must always match: being in the right place is never enough, because when
// the target walks behind someone, that someone is exactly where the target should be.
//
// Crowded and occluded:
//   - crowded:  the target's box touches another person's box. The clothes must match
//               more closely, and the clothes model does not learn (it would learn the
//               other person's colours).
//   - occluded: the target is missing where another person is (it walked behind them).
//               The caller waits longer before giving up, and the first match after it
//               is flagged (after_occlusion) so the caller can check the face.
// If no box matches, the target is "missing"; the caller decides when it is lost.
#pragma once

#include <opencv2/opencv.hpp>

#include <algorithm>
#include <cmath>
#include <vector>

class TargetTracker
{
public:
    // Tuning, in one place
    static constexpr double MIN_IOU = 0.10;            // overlap that counts as "same place"
    static constexpr double MAX_JUMP = 0.75;           // or: centre within 0.75 box sizes of the prediction
    static constexpr double JUMP_GROWTH = 1.0;         // while missing, that distance grows 1 box size per second
    static constexpr double MIN_APPEARANCE = 0.40;     // clothes similarity needed (0..1)
    static constexpr double CROWDED_APPEARANCE = 0.50; // ... and when next to / behind someone
    static constexpr double CROWD_OVERLAP = 0.15;      // share of the smaller box two boxes must overlap to touch
    static constexpr double LEARN_RATE = 0.10;         // how fast the clothes model follows light changes

    void start(const cv::Rect& box, const cv::Mat& frame)
    {
        box_ = box;
        velocity_ = cv::Point2f(0, 0);
        model_ = torso_histogram(frame, box);
        missing_s_ = 0;
        appearance_ = 1;
        crowded_ = occluded_ = was_occluded_ = after_occlusion_ = false;
    }

    // dt: seconds since the previous frame. Returns true when the target was found.
    bool update(const std::vector<cv::Rect>& people, const cv::Mat& frame, double dt)
    {
        const cv::Rect2f pred = predicted(dt);
        const double size = std::max(pred.width, pred.height);
        const double max_jump = MAX_JUMP + JUMP_GROWTH * missing_s_;
        const double min_app = (crowded_ || was_occluded_) ? CROWDED_APPEARANCE : MIN_APPEARANCE;
        after_occlusion_ = false;

        int best = -1;
        double best_score = -1, best_app = 0;
        for (size_t i = 0; i < people.size(); i++)
        {
            const cv::Rect2f cand(people[i]);
            const double iou = (pred & cand).area() / std::max(1.0f, (pred | cand).area());
            const double jump = cv::norm(centre(pred) - centre(cand)) / std::max(1.0, size);
            if (iou < MIN_IOU && jump > max_jump)
                continue;   // too far from where the target should be

            const double app = similarity(model_, torso_histogram(frame, people[i]));
            if (app < min_app)
                continue;   // looks like someone else, even if in the right place

            const double score = iou + app;
            if (score > best_score)
            {
                best = int(i);
                best_score = score;
                best_app = app;
            }
        }

        if (best < 0)
        {
            missing_s_ += dt;
            box_ = pred;   // keep moving the box along the prediction while missing
            velocity_ *= 0.9f;   // ... slowing down: a hidden person often stops
            // Vanished where someone else is: it is behind them
            occluded_ = crowded_ || touches_anyone(box_, people, -1);
            was_occluded_ |= occluded_;
            return false;
        }

        const cv::Rect2f found(people[best]);
        if (dt > 0 && missing_s_ == 0)   // smoothed velocity, in pixels per second
            velocity_ = 0.6f * velocity_ + 0.4f * (centre(found) - centre(box_)) / float(dt);
        else
            velocity_ = cv::Point2f(0, 0);   // just found again: the old velocity no longer holds
        box_ = found;
        missing_s_ = 0;
        appearance_ = best_app;
        after_occlusion_ = was_occluded_;
        occluded_ = was_occluded_ = false;
        crowded_ = touches_anyone(found, people, best);

        // Learn the clothes slowly, only from confident matches, and never next to someone
        if (!crowded_ && best_app >= MIN_APPEARANCE)
        {
            cv::Mat now = torso_histogram(frame, people[best]);
            if (!now.empty())
                cv::addWeighted(model_, 1 - LEARN_RATE, now, LEARN_RATE, 0, model_);
        }
        return true;
    }

    cv::Rect box() const { return box_; }
    double seconds_missing() const { return missing_s_; }
    double appearance() const { return appearance_; }   // clothes similarity of the last match
    bool crowded() const { return crowded_; }            // found, but touching another person
    bool occluded() const { return occluded_; }          // missing behind another person
    bool after_occlusion() const { return after_occlusion_; }   // found again this frame after being hidden

private:
    cv::Rect2f box_;
    cv::Point2f velocity_;
    cv::Mat model_;          // H-S histogram of the target's torso
    double missing_s_ = 0;
    double appearance_ = 0;
    bool crowded_ = false, occluded_ = false, was_occluded_ = false, after_occlusion_ = false;

    static cv::Point2f centre(const cv::Rect2f& r) { return {r.x + r.width / 2, r.y + r.height / 2}; }

    cv::Rect2f predicted(double dt) const
    {
        cv::Rect2f p = box_;
        p.x += velocity_.x * float(dt);
        p.y += velocity_.y * float(dt);
        return p;
    }

    // Does 'box' overlap any person box other than people[skip]?
    static bool touches_anyone(const cv::Rect2f& box, const std::vector<cv::Rect>& people, int skip)
    {
        for (size_t i = 0; i < people.size(); i++)
        {
            if (int(i) == skip)
                continue;
            const cv::Rect2f other(people[i]);
            const float smaller = std::max(1.0f, std::min(box.area(), other.area()));
            if ((box & other).area() / smaller >= CROWD_OVERLAP)
                return true;
        }
        return false;
    }

    // Colour histogram (hue x saturation) of the torso: the middle of the box, without
    // the head, the legs and most of the background around the body.
    static cv::Mat torso_histogram(const cv::Mat& frame, const cv::Rect& box)
    {
        cv::Rect torso(box.x + box.width / 4, box.y + box.height * 15 / 100,
                       box.width / 2, box.height * 40 / 100);
        torso &= cv::Rect(0, 0, frame.cols, frame.rows);
        if (torso.area() < 16)
            return cv::Mat();

        cv::Mat hsv, hist;
        cv::cvtColor(frame(torso), hsv, cv::COLOR_BGR2HSV);
        const int channels[] = {0, 1};
        const int bins[] = {30, 32};
        const float hue[] = {0, 180}, sat[] = {0, 256};
        const float* ranges[] = {hue, sat};
        cv::calcHist(&hsv, 1, channels, cv::Mat(), hist, 2, bins, ranges);
        cv::normalize(hist, hist, 1, 0, cv::NORM_L1);
        return hist;
    }

    // 1 = same colours, 0 = nothing in common (1 - Bhattacharyya distance)
    static double similarity(const cv::Mat& a, const cv::Mat& b)
    {
        if (a.empty() || b.empty())
            return 0;
        return 1.0 - cv::compareHist(a, b, cv::HISTCMP_BHATTACHARYYA);
    }
};
