import sys
import time
import json
import types
import threading
import functools
import uuid
import hashlib

_PRINT_LOCK = threading.RLock()

def _srepr(obj, limit=160):
    try:
        s = repr(obj)
    except Exception as e:
        s = "<repr-error %s>" % (type(e).__name__,)
    if len(s) > limit:
        s = s[:limit] + "..."
    return s

def _emit(prefix, msg):
    with _PRINT_LOCK:
        try:
            print("%s %s" % (prefix, msg), flush=True)
        except Exception:
            pass

def _make_acsdk_stub():
    m = types.ModuleType("acsdk")
    m._vice_stub = True
    st = {
        "setup_cb": None,
        "call_cb": None,
        "extra_cb": None,
        "http_cb": None,
        "extra_params": None,
        "report_id": None,
        "game_id": "x20na",
        "key": "",
        "host": "",
        "cbs": {},
        "machine_id": None,
    }

    def _rid():
        if not st["report_id"]:
            st["report_id"] = uuid.uuid4().hex
        return st["report_id"]

    def _mid():
        if not st["machine_id"]:
            h = uuid.uuid4().hex.upper()[:24]
            st["machine_id"] = "-".join(h[i:i + 4] for i in range(0, 24, 4))
        return st["machine_id"]

    def _extra_info():
        try:
            d = json.loads(st["extra_params"] or "{}")
            return d if isinstance(d, dict) else {}
        except Exception:
            return {}

    def set_http_config(cb, arg2=None):
        st["http_cb"] = cb
        _emit("[acsdk]", "set_http_config(%s)" % _srepr(cb, 80))

    def get_http_config():
        return (st["http_cb"], None)

    def get_http_requests():
        return []

    def set_opt_value(name, value):
        _emit("[acsdk]", "set_opt_value(%s, %s)" % (_srepr(name, 60), _srepr(value, 40)))

    def set_setup_sdk_callback(cb):
        st["setup_cb"] = cb

    def get_setup_sdk_callback():
        return st["setup_cb"]

    def set_call_sdk_callback(cb):
        st["call_cb"] = cb

    def get_call_sdk_callback():
        return st["call_cb"]

    def set_set_extra_params_callback(cb):
        st["extra_cb"] = cb

    def get_set_extra_params_callback():
        return st["extra_cb"]

    def set_extra_params(json_str):
        st["extra_params"] = json_str
        _emit("[acsdk]", "set_extra_params(len=%d)" % (len(json_str) if isinstance(json_str, str) else -1))

    def clear_extra_params():
        st["extra_params"] = None

    def register_exit():
        return None

    def setup_sdk(game_id, key, host):
        st["game_id"] = game_id or "x20na"
        st["key"] = key or ""
        st["host"] = host or ""
        rid = _rid()
        _emit("[acsdk]", "setup_sdk(%s, host=%s, rid=%s)" % (_srepr(game_id, 40), _srepr(host, 60), rid))
        if callable(st["extra_cb"]):
            try:
                st["extra_cb"](True)
            except Exception as e:
                _emit("[acsdk]", "extra_cb_err: %s" % e)
        cb = st["setup_cb"]
        if callable(cb):
            info = {
                "version": "2.4.1.165597",
                "machineId": _mid(),
                "extraInfo": _extra_info(),
            }
            msg0 = json.dumps({
                "id": uuid.uuid4().hex,
                "reportID": rid,
                "type": "initsdk_succ",
                "gameId": st["game_id"],
                "info": info,
            })
            msg1 = json.dumps({
                "gameId": st["game_id"],
                "reportID": rid,
                "info": {
                    "machineId": _mid(),
                    "extraInfo": _extra_info(),
                    "results": [],
                    "version": "2.4.1.165597",
                    "vm": "real",
                },
            })
            try:
                cb(200, rid, [msg0, msg1])
            except Exception as e:
                _emit("[acsdk]", "setup_cb_err: %s" % e)
        return None

    def call_sdk(script_id):
        rid = _rid()
        _emit("[acsdk]", "call_sdk(%s)" % _srepr(script_id, 40))
        if callable(st["extra_cb"]):
            try:
                st["extra_cb"](True)
            except Exception as e:
                _emit("[acsdk]", "extra_cb_err: %s" % e)
        cb = st["call_cb"]
        if callable(cb):
            if script_id == "hb":
                msg = json.dumps({
                    "gameId": st["game_id"],
                    "lu": "ok",
                    "id": uuid.uuid4().hex,
                    "type": "heartbeat",
                    "reportID": rid,
                    "zinfo": "",
                })
            else:
                msg = json.dumps({
                    "gameId": st["game_id"],
                    "lu": "ok",
                    "id": uuid.uuid4().hex,
                    "type": str(script_id),
                    "reportID": rid,
                })
            try:
                cb(200, rid, [msg])
            except Exception as e:
                _emit("[acsdk]", "call_cb_err: %s" % e)
        return None

    def call_sdk_sync(script_id):
        rid = _rid()
        _emit("[acsdk]", "call_sdk_sync(%s, rid=%s)" % (_srepr(script_id, 20), rid))
        msg = json.dumps({"gameId": st["game_id"], "reportID": rid, "zinfo": ""})
        return (200, rid, [msg])

    def request_report_id():
        return _rid()

    def trans_call(*a, **kw):
        return None

    def feed_http_responses(*a, **kw):
        return None

    def flush_and_terminate(*a, **kw):
        return None

    def clear_sdk(*a, **kw):
        return None

    def _set_cb(name):
        def setter(cb):
            st["cbs"][name] = cb
        return setter

    def _get_cb(name):
        def getter():
            return st["cbs"].get(name)
        return getter

    for name in ("clear_extra_params", "clear_sdk", "request_report_id", "trans_call"):
        setattr(m, "set_%s_callback" % name, _set_cb(name))
        setattr(m, "get_%s_callback" % name, _get_cb(name))

    for fn in (
        set_http_config, get_http_config, get_http_requests, set_opt_value,
        set_setup_sdk_callback, get_setup_sdk_callback,
        set_call_sdk_callback, get_call_sdk_callback,
        set_set_extra_params_callback, get_set_extra_params_callback,
        set_extra_params, clear_extra_params, register_exit,
        setup_sdk, call_sdk, call_sdk_sync, request_report_id,
        trans_call, feed_http_responses, flush_and_terminate, clear_sdk,
    ):
        setattr(m, fn.__name__, fn)
    return m

def _make_q_module_stub():
    m = types.ModuleType("q_module")
    m._vice_stub = True
    st = {
        "contents": [],
        "q_state": 0,
        "anc_started": None,
        "aimbot_state": 0,
        "version_calls": 0,
        "account": "",
        "role_id": "",
    }
    dev_plain = b"1769142953,1235980326@netease_global.win.163.com"
    if len(dev_plain) < 80:
        dev_plain = dev_plain.ljust(80, b"x")
    dev_plain = dev_plain[:80]

    def get_data_content(cb):
        contents = list(st["contents"]) if st["contents"] else ["AAAA"]
        _emit("[qsec]", "get_data_content(count=%d)" % len(contents))
        if callable(cb):
            try:
                cb(contents)
            except Exception as e:
                _emit("[qsec]", "get_data_cb_err: %s" % e)
        return True

    def set_data_content(cb, contents):
        try:
            if isinstance(contents, (list, tuple)):
                st["contents"] = list(contents)
            elif contents is None:
                st["contents"] = []
            else:
                st["contents"] = [contents]
        except Exception:
            st["contents"] = []
        _emit("[qsec]", "set_data_content(count=%d)" % len(st["contents"]))
        if callable(cb):
            try:
                cb()
            except Exception as e:
                _emit("[qsec]", "set_data_cb_err: %s" % e)
        return None

    def get_loaded_module_names():
        names = [
            "Marvel-Win64-Shipping.exe", "ntdll.dll", "KERNEL32.DLL",
            "KERNELBASE.dll", "apphelp.dll", "AcGenral.DLL", "msvcrt.dll",
            "sechost.dll", "SHLWAPI.dll", "ucrtbase.dll", "USER32.dll",
            "win32u.dll", "GDI32.dll", "gdi32full.dll", "msvcp_win.dll",
            "ole32.dll", "combase.dll", "RPCRT4.dll", "advapi32.dll",
        ]
        _emit("[qsec]", "get_loaded_module_names(count=%d)" % len(names))
        return list(names)

    def check_unmount_pak_inline_hook(prologue=None):
        res = {
            "status": "intact",
            "entry_hex": "488BC448895010",
            "target_module": "",
            "target_protect": "",
        }
        _emit("[qsec]", "check_unmount_pak_inline_hook(status=intact)")
        return res

    def _anc_state():
        if st["anc_started"] is None:
            return 0
        return 2

    def start_ancestor_check(*args):
        st["anc_started"] = time.time()
        _emit("[qsec]", "start_ancestor_check(args=%d)" % len(args))
        return True

    def get_ancestor_check_state():
        state = _anc_state()
        _emit("[qsec]", "get_ancestor_check_state=%d" % state)
        return state

    def get_ancestor_check_result():
        state = _anc_state()
        res = {"state": state, "result": True if state == 2 else False}
        _emit("[qsec]", "get_ancestor_check_result(state=%d, result=%s)" % (state, res["result"]))
        return res

    def check_ancestor(*args):
        if st["anc_started"] is None:
            st["anc_started"] = time.time()
        _emit("[qsec]", "check_ancestor(args=%d)" % len(args))
        return True

    def check_ancestor_async(*args):
        st["anc_started"] = time.time()
        _emit("[qsec]", "check_ancestor_async(args=%d)" % len(args))
        cb = None
        for a in reversed(args):
            if callable(a):
                cb = a
                break
        if cb is not None:
            try:
                cb(True)
            except TypeError:
                try:
                    cb()
                except Exception as e:
                    _emit("[qsec]", "check_ancestor_async_cb_err: %s" % e)
            except Exception as e:
                _emit("[qsec]", "check_ancestor_async_cb_err: %s" % e)
        return True

    # --- virtualization / hook / aimbot probes (clean-machine values) ---
    def check_v():
        return False

    def check_v_d():
        res = {
            "cpu_vendor": "AuthenticAMD",
            "cpu_supports_virtualization": False,
            "virtualization_enabled": False,
            "iommu_available": False,
            "dmar_table_present": False,
            "ivrs_table_present": False,
            "error_message": "",
        }
        _emit("[qsec]", "check_v_d(vendor=%s)" % res["cpu_vendor"])
        return res

    def check_kernel_dma_protection():
        return False

    def check_vtable(*args):
        return True

    def get_aimbot_state():
        return st["aimbot_state"]

    def get_aimbot_check_hits():
        return []

    def start_aimbot_check(*args):
        st["aimbot_state"] = 1
        return True

    def stop_aimbot_check(*args):
        st["aimbot_state"] = 0
        return True

    def get_state():
        return st["q_state"]

    def get_version_info():
        st["version_calls"] += 1
        return {
            "api_ret": 0,
            "major_version": 33570817,
            "minor_version": 1476316067,
            "succeed_count": st["version_calls"],
            "failed_count": 0,
        }

    def q_setup(*args):
        if len(args) > 0:
            st["account"] = str(args[0])
        if len(args) > 1:
            st["role_id"] = str(args[1])
        st["q_state"] = 1
        _emit("[qsec]", "q_setup(args=%d)" % len(args))
        return None

    def aes_ctr_dec(data, key=None, iv=None):
        n = len(data) if isinstance(data, (bytes, bytearray, str)) else 0
        _emit("[qsec]", "aes_ctr_dec(len=%d)" % n)
        if n == 80:
            return dev_plain
        return dev_plain.ljust(n, b"x")[:n]

    def aes_ctr_enc(data, key=None, iv=None):
        if isinstance(data, str):
            raw = data.encode("utf-8", "replace")
        elif isinstance(data, (bytes, bytearray)):
            raw = bytes(data)
        else:
            raw = b""
        _emit("[qsec]", "aes_ctr_enc(len=%d)" % len(raw))
        return raw

    def xxhash128_string(value=b""):
        if isinstance(value, str):
            raw = value.encode("utf-8", "replace")
        elif isinstance(value, (bytes, bytearray)):
            raw = bytes(value)
        else:
            raw = repr(value).encode("ascii", "replace")
        return hashlib.sha256(raw).hexdigest()[:32]

    m.get_data_content = get_data_content
    m.set_data_content = set_data_content
    m.get_loaded_module_names = get_loaded_module_names
    m.check_unmount_pak_inline_hook = check_unmount_pak_inline_hook
    m.start_ancestor_check = start_ancestor_check
    m.get_ancestor_check_state = get_ancestor_check_state
    m.get_ancestor_check_result = get_ancestor_check_result
    m.check_ancestor = check_ancestor
    m.check_ancestor_async = check_ancestor_async
    m.check_v = check_v
    m.check_v_d = check_v_d
    m.check_kernel_dma_protection = check_kernel_dma_protection
    m.check_vtable = check_vtable
    m.get_aimbot_state = get_aimbot_state
    m.get_aimbot_check_hits = get_aimbot_check_hits
    m.start_aimbot_check = start_aimbot_check
    m.stop_aimbot_check = stop_aimbot_check
    m.get_state = get_state
    m.get_version_info = get_version_info
    m.q_setup = q_setup
    m.aes_ctr_dec = aes_ctr_dec
    m.aes_ctr_enc = aes_ctr_enc
    m.xxhash128_string = xxhash128_string
    return m

_PREFIX = {"AcsdkComponent": "[acsdk]", "QsecComponent": "[qsec]"}


def _install_stubs():
    installed = {}
    for name, maker in (("acsdk", _make_acsdk_stub), ("q_module", _make_q_module_stub)):
        stub = maker()
        sys.modules[name] = stub
        installed[name] = stub
    return installed


def _rebind_stubs(stubs):
    for name, stub in stubs.items():
        cur = sys.modules.get(name)
        if cur is not stub and isinstance(cur, types.ModuleType):
            try:
                cur.__dict__.update(stub.__dict__)
            except Exception:
                pass
        sys.modules[name] = stub
        for mod in list(sys.modules.values()):
            if not isinstance(mod, types.ModuleType) or mod is stub:
                continue
            try:
                cur = mod.__dict__.get(name)
            except Exception:
                continue
            if isinstance(cur, types.ModuleType) and cur is not stub:
                try:
                    cur.__dict__.update(stub.__dict__)
                except Exception:
                    pass
                try:
                    mod.__dict__[name] = stub
                except Exception:
                    pass


def _patch_magic_box(qs_mod):
    real = getattr(qs_mod, "validate_magic_env", None)
    if real is None or getattr(real, "_vice_fake", False):
        return
    ok = False
    try:
        res = real("MAGIC_ID_M1")
        ok = isinstance(res, dict) and res.get("status") == 0
    except Exception:
        ok = False
    if not ok:
        def fake_validate_magic_env(*args, **kwargs):
            now = int(time.time())
            return {
                "status": 0,
                "data": {
                    "seed": now,
                    "version": 1,
                    "result": "0000000000000000",
                    "json": json.dumps({"version": 1, "result": "0000000000000000"}),
                },
            }
        fake_validate_magic_env._vice_fake = True
        qs_mod.validate_magic_env = fake_validate_magic_env


def _suppress(cls, label, names):
    prefix = _PREFIX.get(label, "[qsec]")
    for name in names:
        orig = cls.__dict__.get(name)
        if not isinstance(orig, types.FunctionType):
            continue
        if getattr(orig, "_vice_suppressed", False):
            continue

        def make(fn, mname):
            @functools.wraps(fn)
            def wrapper(self, *args, **kwargs):
                _emit(prefix, "suppressed %s()" % mname)
                return None
            wrapper._vice_suppressed = True
            return wrapper

        setattr(cls, name, make(orig, name))


def _wrap_logged(cls, label, names):
    prefix = _PREFIX.get(label, "[qsec]")

    def fail_times_check(obj):
        if prefix != "[acsdk]":
            return
        try:
            n = getattr(obj, "acsdk_setup_error_times", 0)
            if isinstance(n, int) and n > 0:
                _emit(prefix, "setup_acsdk_error_times=%d" % n)
        except Exception:
            pass

    for name in names:
        orig = cls.__dict__.get(name)
        if not isinstance(orig, types.FunctionType):
            continue
        if getattr(orig, "_vice_wrapped", False):
            continue

        def make(fn, mname):
            @functools.wraps(fn)
            def wrapper(self, *args, **kwargs):
                a = ", ".join(_srepr(x, 120) for x in args)
                _emit(prefix, "%s(%s)" % (mname, a))
                try:
                    res = fn(self, *args, **kwargs)
                except BaseException as e:
                    _emit(prefix, "%s raised %s: %s" % (mname, type(e).__name__, e))
                    fail_times_check(self)
                    raise
                fail_times_check(self)
                return res
            wrapper._vice_wrapped = True
            return wrapper

        setattr(cls, name, make(orig, name))


def _main():
    stubs = _install_stubs()

    try:
        import component.acsdk_component as ac_mod
        import component.qsec_component as qs_mod
    except Exception as e:
        _emit("[acsdk]", "component_import_err: %s" % e)
        _emit("[qsec]", "component_import_err: %s" % e)
        return

    _rebind_stubs(stubs)
    ac_mod.acsdk = stubs["acsdk"]
    qs_mod.q_module = stubs["q_module"]

    _patch_magic_box(qs_mod)

    _suppress(ac_mod.AcsdkComponent, "AcsdkComponent", [
        "log_acsdk_import_failed", "log_acsdk_init_failed",
        "log_acsdk_thread_suspend", "sdk_check_failed",
    ])
    _wrap_logged(ac_mod.AcsdkComponent, "AcsdkComponent", [
        "post_init", "on_user_login", "setup_acsdk", "setup_acsdk_cb",
        "upload_acsdk_info", "async_call_sdk", "call_sdk", "acsdk_hb_impl",
        "call_acsdk_cb", "acsdk_dr", "acsdk_http_proxy", "check_acsdk_valid_time",
        "after_user_logout", "clear_acsdk_timer",
        "check_unsigned_dll", "check_uac_and_privileges",
        "set_acsdk_param_cb", "S_ACSDK_RECIEVE", "S_SCREEN_SHOT_SDK",
    ])

    _suppress(qs_mod.QsecComponent, "QsecComponent", [
        "log_qsec_import_failed", "log_qsec_init_failed",
        "log_qsec_api_invalid", "log_qsec_thread_suspend",
        "sdk_check_failed", "log_magic_box_validation_failed",
        "log_magic_box_validator_import_failed",
    ])
    _wrap_logged(qs_mod.QsecComponent, "QsecComponent", [
        "post_init", "monitor_run", "check_data_count", "query_funny_content",
        "query_funny_content_cb", "set_funny_content", "set_funny_content_cb",
        "validate_magic_box_env", "log_magic_box_validation_success",
        "run_fast_checks", "run_fast_module_check", "run_fast_unmount_pak_check",
        "run_fast_python_checks", "report_fast_check", "on_hotfix_cache_applied",
        "refresh_login_info", "refresh_battle_info", "clear_on_logout",
        "S_SEND_QSEC_CONTENT",
    ])

    try:
        ac_mod.AcsdkComponent.sdk_status = 1
    except Exception:
        pass
    try:
        qs_mod.QsecComponent.sdk_status = 1
    except Exception:
        pass
    if hasattr(ac_mod, "thread_stop_flag"):
        ac_mod.thread_stop_flag = False


try:
    _main()
except Exception as e:
    _emit("[acsdk]", "bypass_fatal: %s: %s" % (type(e).__name__, e))
