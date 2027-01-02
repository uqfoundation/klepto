#!/usr/bin/env python
"""
keys that differ only by '-' and '_' don't share a directory
"""
import os
import shutil
import tempfile
from klepto.archives import dir_archive, hdfdir_archive

def check(archive, **kwds):
    for keys in (('file-1', 'file_1'), ('file_1', 'file-1'), (-1, '_1')):
        root = tempfile.mkdtemp()
        try:
            cache = archive(root, cached=False, **kwds)
            a, b = keys
            cache[a] = 1
            cache[b] = 2
            fresh = archive(root, cached=False, **kwds)
            assert dict(fresh.__asdict__()) == {a: 1, b: 2}
            assert fresh[a] == 1 and fresh[b] == 2
        finally:
            shutil.rmtree(root)

def check_old_layout(archive, **kwds):
    root = tempfile.mkdtemp()
    try:
        cache = archive(root, cached=False, **kwds)
        cache['file-1'] = 1
        # older versions used the directory 'K_file_1' for 'file-1'
        new, = os.listdir(root)
        os.rename(os.path.join(root, new), os.path.join(root, 'K_file_1'))
        assert cache['file-1'] == 1
        assert list(cache.keys()) == ['file-1']
        assert 'file_1' not in cache
        assert cache.get('file_1') is None
        assert cache.pop('file_1', None) is None
        del cache['file_1']
        assert cache['file-1'] == 1
        cache['file-1'] = 3 # overwriting an old entry doesn't duplicate it
        assert dict(cache.__asdict__()) == {'file-1': 3}
        new, = os.listdir(root)
        os.rename(os.path.join(root, new), os.path.join(root, 'K_file_1'))
        cache['file_1'] = 2 # must keep the old 'file-1' entry
        assert dict(cache.__asdict__()) == {'file-1': 3, 'file_1': 2}
        assert cache.pop('file-1') == 3
        assert dict(cache.__asdict__()) == {'file_1': 2}
    finally:
        shutil.rmtree(root)

def check_old_json_tuple():
    root = tempfile.mkdtemp()
    try:
        cache = dir_archive(root, cached=False, protocol='json')
        cache[(1, -2)] = 1
        new, = os.listdir(root)
        os.rename(os.path.join(root, new), os.path.join(root, 'K_(1, _2)'))
        assert cache[(1, -2)] == 1 # json reads the key back as a list
    finally:
        shutil.rmtree(root)

def test_dir_archive():
    check_old_json_tuple()
    for kwds in ({}, {'serialized': False}):
        check(dir_archive, **kwds)
        check_old_layout(dir_archive, **kwds)

def test_hdfdir_archive():
    try:
        import h5py
    except ImportError:
        return
    check(hdfdir_archive)
    check_old_layout(hdfdir_archive)

if __name__ == '__main__':
    test_dir_archive()
    test_hdfdir_archive()
