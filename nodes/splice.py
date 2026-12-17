"""Put only the regenerated regions back into the original recording.

PlayDiffusion re-vocodes the whole clip. To keep the rest of the take
untouched, copy each regenerated region into the original waveform with a
short crossfade. Pure numpy so it can be unit tested without torch.
"""

import numpy as np

FRAME_RATE = 50  # PlayDiffusion audio tokens per second


def map_chunks(chunks):
    """Turn model chunks into (orig_start, orig_end, out_start, out_end) frames.

    Upstream resumes unchanged tokens at ``end_frame + 1``, so each edit shifts
    what follows by ``n_frames - (end - start + 1)``. Returns None when a long
    edit was split into sub-chunks without their own boundaries.
    """
    regions, offset = [], 0
    for chunk in chunks:
        start, end, n_frames = chunk["start_frame"], chunk["end_frame"], chunk["n_frames"]
        if start is None or end is None:
            return None
        regions.append((start, end, start + offset, start + offset + n_frames))
        offset += n_frames - (end - start + 1)
    return regions


def _join(left, right, overlap):
    if overlap <= 0:
        return np.concatenate([left, right], axis=-1)
    fade = np.linspace(0.0, 1.0, overlap, dtype=np.float32)
    mixed = left[..., -overlap:] * (1.0 - fade) + right[..., :overlap] * fade
    return np.concatenate([left[..., :-overlap], mixed, right[..., overlap:]], axis=-1)


def splice(original, generated, sample_rate, regions, fade_ms=20.0):
    """Splice ``generated`` regions into ``original``.

    Both are float arrays of shape (channels, samples) at ``sample_rate``;
    a mono ``generated`` is copied to every channel of ``original``.
    """
    generated = np.broadcast_to(generated, (original.shape[0], generated.shape[-1]))
    total, gen_total = original.shape[-1], generated.shape[-1]
    half = int(sample_rate * fade_ms / 2000)

    def sample(frame, limit):
        return min(max(round(frame * sample_rate / FRAME_RATE), 0), limit)

    spans = [(sample(a, total), sample(b, total), sample(c, gen_total), sample(d, gen_total))
             for a, b, c, d in regions]

    out = original[:, :0]
    cursor, overlap = 0, 0
    for index, (start, end, out_start, out_end) in enumerate(spans):
        next_start = spans[index + 1][0] if index + 1 < len(spans) else total
        head = max(min(half, start - cursor, out_start), 0)
        tail = max(min(half, (next_start - end) // 2, gen_total - out_end), 0)
        out = _join(out, original[:, cursor:start + head], overlap)
        out = _join(out, generated[:, out_start - head:out_end + tail], 2 * head)
        cursor, overlap = end - tail, 2 * tail
    return _join(out, original[:, cursor:], overlap)
