"""Read a matching browser's Windows media timeline without controlling playback."""
import asyncio
from datetime import datetime, timezone
import math
import re
import time


def title_matches(expected, actual):
    def normal(value):
        return re.sub(r'\s+',' ',str(value).replace('\u200b','')).strip().casefold()
    a,b=normal(expected),normal(actual)
    return bool(a and b and (a==b or (min(len(a),len(b))>=12 and (a in b or b in a))))


def seconds(value):
    return float(value.total_seconds()) if hasattr(value,'total_seconds') else float(value)


def timeline_snapshot(timeline, playing, rate=1., now=None):
    now=now or datetime.now(timezone.utc)
    start,end,position=map(seconds,(timeline.start_time,timeline.end_time,timeline.position))
    duration=end-start
    if not all(math.isfinite(x) for x in (start,end,position,duration)) or duration<=0:return None
    rate=float(getattr(rate,'value',rate) or 1.) if playing else 0.
    if not math.isfinite(rate) or not 0<=rate<=16:rate=1. if playing else 0.
    updated=getattr(timeline,'last_updated_time',None)
    age=0.
    if isinstance(updated,datetime) and updated.year>=2000:
        if updated.tzinfo is None:updated=updated.replace(tzinfo=timezone.utc)
        age=max(0.,(now-updated).total_seconds())
    position=max(0.,min(duration,position-start+age*rate))
    return {'position_seconds':position,'lyric_position_seconds':position,'lyric_clock_epoch':now.timestamp(),
            'duration_seconds':duration,'paused':not playing,'speed':rate,'progress_available':True}


class BrowserTimeline:
    def __init__(self):
        self.manager=None
        self.retry_after=0.

    async def _read(self,title):
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status
        if self.manager is None:self.manager=await Manager.request_async()
        for session in self.manager.get_sessions():
            source=str(session.source_app_user_model_id).casefold()
            if not any(browser in source for browser in ('chrome','edge','firefox','brave','vivaldi','opera')):continue
            media=await session.try_get_media_properties_async()
            if not title_matches(title,media.title):continue
            playback=session.get_playback_info()
            if playback.playback_status not in (Status.PLAYING,Status.PAUSED):continue
            return timeline_snapshot(session.get_timeline_properties(),playback.playback_status==Status.PLAYING,
                                     getattr(playback,'playback_rate',1.))
        return None

    def read(self,title):
        if time.monotonic()<self.retry_after:return None
        async def bounded():return await asyncio.wait_for(self._read(title),1.2)
        try:return asyncio.run(bounded())
        except (ImportError, OSError, RuntimeError, ValueError, TimeoutError):
            self.retry_after=time.monotonic()+10
            return None
