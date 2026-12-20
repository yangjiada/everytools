"""Low-level SDK interface. Hold SDK_LOCK across multi-call transactions."""

from typing import Optional, Union

from .dll_loader import SDK_LOCK, get_dll_loader
from .result import _full_path, _read_uint64
from ..constants import SortType, RequestFlag


class EverythingAPI:
    def __init__(self, machine: Optional[int] = None):
        self._dll_loader = get_dll_loader(machine)
        self._dll = self._dll_loader.everything_dll

    def set_search(self, search: str) -> None:
        with SDK_LOCK:
            self._dll.Everything_SetSearchW(search)

    def set_match_path(self, enable: bool) -> None:
        with SDK_LOCK:
            self._dll.Everything_SetMatchPath(enable)

    def set_match_case(self, enable: bool) -> None:
        with SDK_LOCK:
            self._dll.Everything_SetMatchCase(enable)

    def set_match_whole_word(self, enable: bool) -> None:
        with SDK_LOCK:
            self._dll.Everything_SetMatchWholeWord(enable)

    def set_regex(self, enable: bool) -> None:
        with SDK_LOCK:
            self._dll.Everything_SetRegex(enable)

    def set_max(self, max_results: int) -> None:
        with SDK_LOCK:
            self._dll.Everything_SetMax(max_results)

    def set_offset(self, offset: int) -> None:
        with SDK_LOCK:
            self._dll.Everything_SetOffset(offset)

    def set_sort(self, sort_type: Union[SortType, int]) -> None:
        with SDK_LOCK:
            self._dll.Everything_SetSort(sort_type)

    def set_request_flags(self, flags: Union[RequestFlag, int]) -> None:
        with SDK_LOCK:
            self._dll.Everything_SetRequestFlags(flags)

    def get_search(self) -> str:
        return self._dll.Everything_GetSearchW() or ''

    def get_match_path(self) -> bool:
        return bool(self._dll.Everything_GetMatchPath())

    def get_match_case(self) -> bool:
        return bool(self._dll.Everything_GetMatchCase())

    def get_match_whole_word(self) -> bool:
        return bool(self._dll.Everything_GetMatchWholeWord())

    def get_regex(self) -> bool:
        return bool(self._dll.Everything_GetRegex())

    def get_max(self) -> int:
        return self._dll.Everything_GetMax()

    def get_offset(self) -> int:
        return self._dll.Everything_GetOffset()

    def get_last_error(self) -> int:
        return self._dll.Everything_GetLastError()

    def get_sort(self) -> int:
        return self._dll.Everything_GetSort()

    def get_request_flags(self) -> int:
        return self._dll.Everything_GetRequestFlags()

    def query(self, wait: bool = True) -> bool:
        with SDK_LOCK:
            result = self._dll.Everything_QueryW(wait)
            if not result:
                self._dll_loader.check_error()
            return bool(result)

    def sort_results_by_path(self) -> None:
        with SDK_LOCK:
            self._dll.Everything_SortResultsByPath()

    def reset(self) -> None:
        with SDK_LOCK:
            self._dll.Everything_Reset()

    def get_num_file_results(self) -> int:
        return self._dll.Everything_GetNumFileResults()

    def get_num_folder_results(self) -> int:
        return self._dll.Everything_GetNumFolderResults()

    def get_num_results(self) -> int:
        return self._dll.Everything_GetNumResults()

    def get_tot_file_results(self) -> int:
        return self._dll.Everything_GetTotFileResults()

    def get_tot_folder_results(self) -> int:
        return self._dll.Everything_GetTotFolderResults()

    def get_tot_results(self) -> int:
        return self._dll.Everything_GetTotResults()

    def is_volume_result(self, index: int) -> bool:
        return bool(self._dll.Everything_IsVolumeResult(index))

    def is_folder_result(self, index: int) -> bool:
        return bool(self._dll.Everything_IsFolderResult(index))

    def is_file_result(self, index: int) -> bool:
        return bool(self._dll.Everything_IsFileResult(index))

    def get_result_file_name(self, index: int) -> str:
        return self._dll.Everything_GetResultFileNameW(index) or ''

    def get_result_path(self, index: int) -> str:
        return self._dll.Everything_GetResultPathW(index) or ''

    def get_result_extension(self, index: int) -> str:
        return self._dll.Everything_GetResultExtensionW(index) or ''

    def get_result_size(self, index: int) -> int:
        return _read_uint64(self._dll.Everything_GetResultSize, index) or 0

    def get_result_date_created(self, index: int) -> Optional[int]:
        return _read_uint64(self._dll.Everything_GetResultDateCreated, index) or None

    def get_result_date_modified(self, index: int) -> Optional[int]:
        return _read_uint64(self._dll.Everything_GetResultDateModified, index) or None

    def get_result_date_accessed(self, index: int) -> Optional[int]:
        return _read_uint64(self._dll.Everything_GetResultDateAccessed, index) or None

    def get_result_attributes(self, index: int) -> int:
        return self._dll.Everything_GetResultAttributes(index)

    def get_result_full_path_name(self, index: int) -> str:
        with SDK_LOCK:
            return _full_path(self._dll, index)

    def get_result_run_count(self, index: int) -> int:
        return self._dll.Everything_GetResultRunCount(index)

    def get_result_date_run(self, index: int) -> Optional[int]:
        return _read_uint64(self._dll.Everything_GetResultDateRun, index) or None

    def get_result_date_recently_changed(self, index: int) -> Optional[int]:
        return _read_uint64(self._dll.Everything_GetResultDateRecentlyChanged, index) or None

    def get_result_highlighted_file_name(self, index: int) -> str:
        return self._dll.Everything_GetResultHighlightedFileNameW(index) or ''

    def get_result_highlighted_path(self, index: int) -> str:
        return self._dll.Everything_GetResultHighlightedPathW(index) or ''

    def get_result_highlighted_full_path_and_file_name(self, index: int) -> str:
        return self._dll.Everything_GetResultHighlightedFullPathAndFileNameW(index) or ''

    def get_result_list_sort(self) -> int:
        return self._dll.Everything_GetResultListSort()

    def get_result_list_request_flags(self) -> int:
        return self._dll.Everything_GetResultListRequestFlags()

    def get_result_file_list_file_name(self, index: int) -> str:
        return self._dll.Everything_GetResultFileListFileNameW(index) or ''

    def is_query_reply(self, message: int, wparam: int, lparam: int, reply_id: int) -> bool:
        with SDK_LOCK:
            return bool(self._dll.Everything_IsQueryReply(message, wparam, lparam, reply_id))

    def set_reply_window(self, window_handle: int) -> None:
        with SDK_LOCK:
            self._dll.Everything_SetReplyWindow(window_handle)

    def set_reply_id(self, reply_id: int) -> None:
        with SDK_LOCK:
            self._dll.Everything_SetReplyID(reply_id)

    def get_reply_window(self) -> int:
        return self._dll.Everything_GetReplyWindow()

    def get_reply_id(self) -> int:
        return self._dll.Everything_GetReplyID()

    def get_run_count_from_file_name(self, file_name: str) -> int:
        return self._dll.Everything_GetRunCountFromFileNameW(file_name)

    def set_run_count_from_file_name(self, file_name: str, run_count: int) -> bool:
        with SDK_LOCK:
            return bool(self._dll.Everything_SetRunCountFromFileNameW(file_name, run_count))

    def inc_run_count_from_file_name(self, file_name: str) -> int:
        return self._dll.Everything_IncRunCountFromFileNameW(file_name)

    def cleanup(self) -> None:
        with SDK_LOCK:
            self._dll.Everything_CleanUp()

    def get_major_version(self) -> int:
        return self._dll.Everything_GetMajorVersion()

    def get_minor_version(self) -> int:
        return self._dll.Everything_GetMinorVersion()

    def get_revision(self) -> int:
        return self._dll.Everything_GetRevision()

    def get_build_number(self) -> int:
        return self._dll.Everything_GetBuildNumber()

    def exit(self) -> None:
        self._dll.Everything_Exit()

    def is_db_loaded(self) -> bool:
        return bool(self._dll.Everything_IsDBLoaded())

    def is_admin(self) -> bool:
        return bool(self._dll.Everything_IsAdmin())

    def is_app_data(self) -> bool:
        return bool(self._dll.Everything_IsAppData())

    def rebuild_db(self) -> None:
        self._dll.Everything_RebuildDB()

    def update_all_folder_indexes(self) -> None:
        self._dll.Everything_UpdateAllFolderIndexes()

    def save_db(self) -> None:
        self._dll.Everything_SaveDB()

    def save_run_history(self) -> None:
        self._dll.Everything_SaveRunHistory()

    def delete_run_history(self) -> None:
        self._dll.Everything_DeleteRunHistory()

    def get_target_machine(self) -> int:
        return self._dll.Everything_GetTargetMachine()


_api_instance = None


def get_api(machine: Optional[int] = None) -> EverythingAPI:
    global _api_instance
    with SDK_LOCK:
        if _api_instance is None:
            _api_instance = EverythingAPI(machine)
        elif machine is not None:
            get_dll_loader(machine)
        return _api_instance
