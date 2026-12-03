"""Frame-accurate moving photographic cutaways over continuous production sound."""
import io
from pathlib import Path

from PIL import Image, ImageOps

SIZE = (1080, 1920)


class Cutaways:
    def __init__(self, source: Path, cuts):
        self.by_frame = {}
        self.photos = {}
        for cut in cuts:
            with Image.open(source / cut["photo"]) as photo:
                self.photos[cut["photo"]] = ImageOps.exif_transpose(photo).convert("RGB")
            first, last = cut["frames"]
            for frame in range(first, last + 1):
                if frame in self.by_frame:
                    raise ValueError(f"Overlapping cutaway at frame {frame}")
                self.by_frame[frame] = cut

    def exposure(self, frame, background):
        cut = self.by_frame.get(frame)
        if cut is None:
            return background.read_bytes()
        first, last = cut["frames"]
        u = (frame - first) / (last - first)
        t = .55 * u + .45 * u * u * (3 - 2 * u)
        photo = self.photos[cut["photo"]]
        zoom, cx, cy = [a + (b - a) * t for a,b in zip(cut["start_view"], cut["end_view"])]
        step = min(photo.width / SIZE[0], photo.height / SIZE[1]) / zoom
        viewport = [dim * step for dim in SIZE]
        left, top = [max(0., min(dim - span, dim * anchor - span * .5))
                     for dim, span, anchor in zip(photo.size, viewport, (cx, cy))]
        img = photo.transform(SIZE, Image.Transform.AFFINE, (step, 0, left, 0, step, top),
                              resample=Image.Resampling.BICUBIC)
        into, out = cut["blend_frames"]
        opacity = min(1., (frame - first + 1) / max(1, into),
                          (last - frame + 1) / max(1, out))
        if opacity < 1:
            with Image.open(background) as plate:
                img = Image.blend(plate.convert("RGB"), img, opacity * opacity * (3 - 2 * opacity))
        data = io.BytesIO()
        img.save(data, format="JPEG", quality=96, subsampling=0)
        return data.getvalue()


def repair_exposure(cut, frame, plates):
    """Match Sanka's words to the blue tape on the recorder at the kiosk."""
    first,last=cut["frames"]
    phase=(frame-first)/(last-first)
    ease=phase*phase*(3-2*phase)
    start,end=cut["zoom"]
    scale=1/(start+(end-start)*ease)
    with Image.open(plates[cut["source_first"]-1+frame-first]) as original:
        x,y=[dim*(1-scale)*anchor for dim,anchor in zip(original.size,cut["anchor"])]
        tight=original.transform(SIZE,Image.Transform.AFFINE,(scale,0,x,0,scale,y),
                                 resample=Image.Resampling.BICUBIC)
        output=io.BytesIO()
        tight.save(output,format="JPEG",quality=96,subsampling=0)
        return output.getvalue()
