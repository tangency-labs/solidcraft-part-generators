"""Deterministic ZIP metadata shared by release and Workshop packaging."""
import datetime
import os
import zipfile

EPOCH = 315532800  # ZIP's first representable date: 1980-01-01 UTC.


def source_epoch():
    """Use an explicit release timestamp or a constant, never the checkout's clock."""
    return int(os.environ.get('SOURCE_DATE_EPOCH') or EPOCH)


def write_zip(destination, files, epoch, directories=()):
    """Write archive-relative names and bytes without inheriting filesystem metadata."""
    when = datetime.datetime.fromtimestamp(
        max(EPOCH, min(epoch, 4354819198)), datetime.timezone.utc).timetuple()[:6]
    entries = {name: (data, False) for name, data in files.items()}
    entries.update({name: (b'', True) for name in directories})
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, (data, directory) in sorted(entries.items()):
            info = zipfile.ZipInfo(name, when)
            info.create_system = 3
            info.external_attr = ((0o40755 << 16) | 0x10) if directory else (0o100644 << 16)
            info.compress_type = zipfile.ZIP_STORED if directory else zipfile.ZIP_DEFLATED
            archive.writestr(info, data, compresslevel=9)
