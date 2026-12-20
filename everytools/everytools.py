"""The original dictionary API, including the historic keyword spellings."""

from .constants import RequestFlag, SortType
from .core.dll_loader import SDK_LOCK, get_dll_loader
from .core.result import ResultSet
from .query.search import _Query, DEFAULT_FLAGS
from .utils.download import download_sdk_dll as download_dll
from .utils.time_utils import (
    EPOCH_DIFF, POSIX_EPOCH, WINDOWS_EPOCH, WINDOWS_TICKS, WINDOWS_TICKS_TO_POSIX_EPOCH,
    _legacy_date, _ticks,
)

__all__ = [
    "EveryTools", "SortType", "RequestFlag", "download_dll", "get_time", "EPOCH_DIFF",
    "POSIX_EPOCH", "WINDOWS_EPOCH", "WINDOWS_TICKS", "WINDOWS_TICKS_TO_POSIX_EPOCH",
]


def get_time(filetime):
    return _legacy_date(_ticks(filetime))


class EveryTools:
    def __init__(self, machine=None):
        self._loader = get_dll_loader(machine)
        for key in ("machine", "everything_dll", "major_version", "minor_version",
                    "revision", "build_number", "version"):
            setattr(self, key, getattr(self._loader, key))
        self._params = None
        self.num_total_results = self.num_total_file = self.num_total_folder = 0

    def search(self, keywords, math_path=False, math_case=False, whole_world=False, regex=False):
        self._params = keywords, math_case, math_path, whole_world, regex
        self.num_total_results = self.num_total_file = self.num_total_folder = 0
        counts = _Query(self._loader, *self._params).counts()
        self.num_total_results, self.num_total_file, self.num_total_folder = counts

    def get_search_keyword(self):
        return self._params[0] if self._params else ""

    def get_num_total_results(self):
        return self.num_total_results

    def get_num_total_file(self):
        return self.num_total_file

    def get_num_total_folder(self):
        return self.num_total_folder

    def search_audio(self, keywords=''):
        self.search_ext(
            "aac;ac3;aif;aifc;aiff;au;cda;dts;fla;flac;it;m1a;m2a;m3u;m4a;mid;midi;mka;mod;"
            "mp2;mp3;mpa;ogg;ra;rmi;spc;rmi;snd;umx;voc;wav;wma;xm",
            keywords,
        )

    def search_zip(self, keywords=''):
        self.search_ext(
            "7z;ace;arj;bz2;cab;gz;gzip;jar;r00;r01;r02;r03;r04;r05;r06;r07;r08;r09;r10;r11;"
            "r12;r13;r14;r15;r16;r17;r18;r19;r20;r21;r22;r23;r24;r25;r26;r27;r28;r29;rar;"
            "tar;tgz;z;zip",
            keywords,
        )

    def search_doc(self, keywords=''):
        self.search_ext(
            "c;chm;cpp;csv;cxx;doc;docm;docx;dot;dotm;dotx;h;hpp;htm;html;hxx;ini;java;lua;"
            "mht;mhtml;odt;pdf;potx;potm;ppam;ppsm;ppsx;pps;ppt;pptm;pptx;rtf;sldm;sldx;thmx;"
            "txt;vsd;wpd;wps;wri;xlam;xls;xlsb;xlsm;xlsx;xltm;xltx;xml",
            keywords,
        )

    def search_exe(self, keywords=''):
        self.search(f'ext:bat;cmd;exe;msi;msp;scr {keywords}')

    def search_folder(self, keywords=''):
        self.search(f'folder: {keywords}')

    def search_pic(self, keywords=''):
        self.search(f'ext:ani;bmp;gif;ico;jpe;jpeg;jpg;pcx;png;psd;tga;tif;tiff;webp;wmf {keywords}')

    def search_video(self, keywords=''):
        self.search_ext(
            "3g2;3gp;3gp2;3gpp;amr;amv;asf;avi;bdmv;bik;d2v;divx;drc;dsa;dsm;dss;dsv;evo;"
            "f4v;flc;fli;flic;flv;hdmov;ifo;ivf;m1v;m2p;m2t;m2ts;m2v;m4b;m4p;m4v;mkv;mp2v;"
            "mp4;mp4v;mpe;mpeg;mpg;mpls;mpv2;mpv4;mov;mts;ogm;ogv;pss;pva;qt;ram;ratdvd;rm;"
            "rmm;rmvb;roq;rpm;smil;smk;swf;tp;tpr;ts;vob;vp6;webm;wm;wmp;wmv",
            keywords,
        )

    def search_ext(self, ext, keywords=''):
        self.search(f'ext:{ext} {keywords}')

    def search_in_located(self, path, keywords=''):
        self.search(f'{path} {keywords}')

    def results(self, max_num=None, sort_type=1):
        """Capture this query now, fetch the requested rows on first iteration."""
        if not self.num_total_results or (max_num is not None and max_num < 0):
            return iter(())
        flags = DEFAULT_FLAGS & ~RequestFlag.FULL_PATH_AND_FILE_NAME
        query = _Query(self._loader, *self._params, sort_type, flags)
        return self._records(query, max_num or None)

    @staticmethod
    def _records(query, limit):
        for row in ResultSet(query.dll, limit, convert_date=False, _query=query):
            yield {
                "name": row.name, "path": row.path, "size": row.size,
                "created_date": row.date_created, "modified_date": row.date_modified,
                "file_extension": row.extension, "is_file": int(row.is_file),
                "is_folder": int(row.is_folder), "is_volume": int(row.is_volume),
            }

    def exit(self):
        self.everything_dll.Everything_Exit()

    def set_sort(self, sort_type):
        with SDK_LOCK:
            self.everything_dll.Everything_SetSort(sort_type)

    def get_last_error(self):
        return self.everything_dll.Everything_GetLastError()

    def sort_results_by_path(self):
        with SDK_LOCK:
            self.everything_dll.Everything_SortResultsByPath()

    def is_db_loaded(self):
        return self._loader.is_db_loaded()

    def is_admin(self):
        return self._loader.is_admin()
