from PyInstaller.utils.hooks import copy_metadata

datas = []
for dist_name in ("webrtcvad", "webrtcvad-wheels"):
    try:
        datas = copy_metadata(dist_name)
        break
    except Exception:
        pass
