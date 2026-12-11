import pycolmap, shutil, os, time
t=time.time()
o = pycolmap.IncrementalPipelineOptions()
o.mapper.abs_pose_min_num_inliers = 15
o.mapper.abs_pose_min_inlier_ratio = 0.12
o.mapper.abs_pose_max_error = 16
o.min_num_matches = 10
o.ba_global_max_refinements = 3
shutil.rmtree('sparse3', ignore_errors=True); os.makedirs('sparse3')
maps = pycolmap.incremental_mapping('db2.db', 'img2', 'sparse3', options=o)
print('mapping', time.time()-t)
for k, r in maps.items():
    names=[im.name for im in r.images.values()]
    print('MODEL', k, len(names), 'walk', sum(n.startswith('w_') for n in names), 'ref', sum(n.startswith('r_') for n in names), 'pts', r.num_points3D(), 'err', round(r.compute_mean_reprojection_error(),3))
