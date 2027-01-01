# frame_meter.py -- how smooth the picture on the screen is: pictures a second and the
# slowest gap, from the times pictures reached the screen. No window and no clock of its
# own: every time is passed in, in seconds.

import collections


class FrameMeter:
    """The times of the pictures shown lately, and two numbers from them."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Forget everything: the next picture starts the count again."""
        self.times = collections.deque()   # picture times, oldest first, only the ones still needed
        self.first = None                  # the first picture since the start or a reset

    def _prune(self, now):
        # Keep the pictures of the last two seconds, and the one just before them: the
        # gap that ends at the first of those still counts for slowest().
        cut = now - 2.0
        while len(self.times) > 1 and self.times[1] <= cut:
            self.times.popleft()

    def shown(self, now):
        """A new picture reached the screen at time now."""
        if self.first is None:
            self.first = now
        self.times.append(now)
        self._prune(now)

    def fps(self, now):
        """Pictures with time > now - 1.0. None until 1.0 second has passed since the
        first picture after the start or a reset. With no pictures coming it falls to
        0 within a second; it never sticks."""
        if self.first is None or now - self.first < 1.0:
            return None
        self._prune(now)
        return sum(1 for t in self.times if t > now - 1.0)

    def slowest(self, now):
        """The longest gap in ms among gaps between neighbouring pictures whose later
        picture has time > now - 2.0, and the gap still open (now minus the last
        picture). None before the first picture."""
        if not self.times:
            return None
        self._prune(now)
        cut = now - 2.0
        gaps = [b - a for a, b in zip(self.times, list(self.times)[1:]) if b > cut]
        gaps.append(now - self.times[-1])   # the gap still open
        return max(gaps) * 1000.0


def words(fps, goal, slowest, step_ms, picture_ms, window_ms, paused, steps_s=None):
    """The counter's lines. First the small line: '48/60 fps', pictures on screen then
    the goal (pic_rate); with no goal just '48 fps', and '--/60 fps' while there is no
    number yet. One over the goal is only the counting, so at most the goal is shown.
    Then, for the details: 'slowest 17 ms', 'step 18 ms, picture 15 ms, window 6 ms'
    ('paused' in place of the step while paused), and 'world 57 steps a second' from
    steps_s, left out while paused or while steps_s is None. The slowest line is left
    out while slowest is None. Whole numbers."""
    if fps is None:
        first = "-- fps" if goal is None else "--/%d fps" % goal
    elif goal is None:
        first = "%d fps" % round(fps)
    else:
        first = "%d/%d fps" % (min(round(fps), goal), goal)
    lines = [first]
    if slowest is not None:
        lines.append("slowest %d ms" % round(slowest))
    lines.append(("paused" if paused else "step %d ms" % round(step_ms))
                 + ", picture %d ms, window %d ms" % (round(picture_ms), round(window_ms)))
    if not paused and steps_s is not None:
        lines.append("world %d steps a second" % round(steps_s))
    return lines


def colour(fps, goal):
    """The fps line's colour: green from 90 % of the goal up, yellow from half of it
    up, red below, grey while there is no number yet. Without a goal, measured
    against 60."""
    if fps is None:
        return "#a0a0a0"
    goal = 60 if goal is None else goal
    if fps >= 0.9 * goal:
        return "#5fd35f"
    if fps >= 0.5 * goal:
        return "#ffd75f"
    return "#ff6b6b"
