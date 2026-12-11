import pycolmap, time, os, shutil
t=time.time(); db='db2.db'
if os.path.exists(db): os.remove(db)
eo = pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features = 2500; eo.num_threads = 2
ro = pycolmap.ImageReaderOptions(); ro.camera_model = 'SIMPLE_RADIAL'
pycolmap.extract_features(db, 'img2', camera_mode=pycolmap.CameraMode.SINGLE, reader_options=ro, extraction_options=eo)
print('features', time.time()-t, flush=True)
mo = pycolmap.FeatureMatchingOptions(); mo.num_threads = 2
po = pycolmap.ImportedPairingOptions(); po.match_list_path = 'pairs.txt'
pycolmap.match_image_pairs(db, matching_options=mo, pairing_options=po)
print('matching', time.time()-t, flush=True)
shutil.rmtree('sparse2', ignore_errors=True); os.makedirs('sparse2')
maps = pycolmap.incremental_mapping(db, 'img2', 'sparse2')
print('mapping', time.time()-t, flush=True)
for k, r in maps.items():
    names=[im.name for im in r.images.values()]
    print('MODEL', k, len(names), 'walk', sum(n.startswith('w_') for n in names), 'ref', sum(n.startswith('r_') for n in names), 'pts', r.num_points3D())
