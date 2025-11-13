"""
Plot for a 2x2 grpah of zonal velocity, meridional velocity, temperature and
surface pressure.
"""
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from netCDF4 import Dataset
from tomplot import (tomplot_contours, tomplot_cmap,
                     plot_contoured_field, add_colorbar_ax,
                     regrid_vertical_slice, tomplot_field_title,
                     extract_gusto_vertical_slice,
                     reshape_gusto_data, extract_gusto_field,
                     extract_gusto_coords, area_restriction)
# ---------------------------------------------------------------------------- #
# Directory for results and plots
# ---------------------------------------------------------------------------- #
# When copying this example these should not be relative to this file
results_dir = '../batch_scripts/results/'
results_file_names =[f'{results_dir}/dry_baroclinic_sphere_siqn/field_output.nc', 
                     f'{results_dir}/dry_baroclinic_sphere_euler/field_output.nc',
                     f'{results_dir}/dry_baroclinic_sphere_tr/field_output.nc']
plot_dir = f'{results_dir}'
plot_stems = [f'{plot_dir}/dry_baroclinic_sphere_siqn', 
              f'{plot_dir}/dry_baroclinic_sphere_euler',
              f'{plot_dir}/dry_baroclinic_sphere_tr']

results_dir = f'/scratch/u35z/alexbrown.u35z/gusto_runs/prod_C64_15L_8dcomm0'
plot_dir=f'/home/u35z/alexbrown.u35z/dc_isambard/ridc/plots'
results_file_names =[f'{results_dir}/field_output.nc']
#results_dir = f'/scratch/u35z/alexbrown.u35z/gusto_runs/prod_C48_15L_10dcomm0'
plot_stems = [f'{plot_dir}/dry_baroclinic_sphere_ridc_C64']
# Loop through the two different model results
contour_list = []
for j, (results_file_name, plot_stem) in enumerate(zip(results_file_names, plot_stems)):
    # ---------------------------------------------------------------------------- #
    # Things that should be altered based on the plot
    # ---------------------------------------------------------------------------- #
    # Specify lists for variables that are different between subplots
    field_names = ['u_zonal', 'u_meridional',
                'Temperature', 'Pressure_Vt']
    titles = ['Zonal Velocity', 'Meridional Velocity',
            'Temperature (850 HPa)', 'Surface Pressure']
    slice_along_values = ['z', 'z',
                        'z', 'z']
    field_labels = [ r'$u \ / $ m s$^{-1}$', r'$v \ / $ m s$^{-1}$',
                    r'$T \ / $K', r'$P \ / $Pa']
    remove_contour_vals = [None, None, None, None]
    domain_limit = {'X' : (0, 180), 'Y' : (0, 90)}
    colour_schemes = ['jet', 'jet', 'jet', 'jet']
    contours = ['contour a','contour b','contour c ','contour d']
    # Things that are the same for all subplots
    time_idxs = np.arange(0,12)
    contour_method = 'tricontour'
    slice_at_vals = [0, 0 , 0, 0]
    # 1D grids for vertical regridding
    coords_lon_1d = np.linspace(-180, 180, 50)
    coords_lat_1d = np.linspace(-90, 90, 50)
    # Dictionary to hold plotting grids -- keys are "slice_along" values
    plotting_grids = {'lat': coords_lon_1d, 'lon': coords_lat_1d}
    # Level for horizontal slices
    levels = [0, 0, 1, 0]
    # ---------------------------------------------------------------------------- #
    # Things that are likely the same for all plots
    # ---------------------------------------------------------------------------- #
    data_file = Dataset(results_file_name, 'r')
    for time_idx in time_idxs:
        fig, axarray = plt.subplots(2, 2, figsize=(16, 8), sharey='row')
        # Loop through subplots
        for i, (ax, field_name, field_label, colour_scheme, slice_along, remove_contour, slice_at, title, level, contour) in \
            enumerate(zip(axarray.flatten(), field_names, field_labels,
                        colour_schemes, slice_along_values, remove_contour_vals, slice_at_vals, titles, levels, contours)):
            # ------------------------------------------------------------------------ #
            # Data extraction
            # ------------------------------------------------------------------------ #
            if slice_along == 'z':
                # Extraction
                field_full = extract_gusto_field(data_file, field_name, time_idx)
                coords_X_full, coords_Y_full, coords_Z_full = \
                    extract_gusto_coords(data_file, field_name)
                # Reshape
                field_full, coords_X_full, coords_Y_full, _ = \
                    reshape_gusto_data(field_full, coords_X_full,
                                        coords_Y_full, coords_Z_full)
                # Domain restriction
                field_data, coords_hori, coords_Z = \
                    area_restriction(field_full[:, level], coords_X_full[:, level],
                                    coords_Y_full[:, level], domain_limit)
            else:
                orig_field_data, orig_coords_X, orig_coords_Y, orig_coords_Z = \
                    extract_gusto_vertical_slice(data_file, field_name, time_idx,
                                                slice_along=slice_along, slice_at=slice_at)
                # Slices need regridding as points don't cleanly live along lon or lat = 0.0
                field_data, coords_hori, coords_Z = regrid_vertical_slice(plotting_grids[slice_along],
                                                                        slice_along, slice_at,
                                                                        orig_coords_X, orig_coords_Y,
                                                                        orig_coords_Z, orig_field_data)
            time = data_file['time'][time_idx]
            time_in_days = time / (24*60*60)
            # ------------------------------------------------------------------------ #
            # Plot data
            # ------------------------------------------------------------------------ #
            if j == 0:
                contours = tomplot_contours(field_data)
                contour_list.append(contours)
            else:
                contours = contour_list[i]
            print(i, j, contours)
            
            if time_idx == 0:
                if i == 1:
                    remove_contour = 0
            if i == 2:
                contours = np.arange(220, 320, 10)
            cmap, lines = tomplot_cmap(contours, colour_scheme, remove_contour=remove_contour)
            cf, _ = plot_contoured_field(ax, coords_hori, coords_Z, field_data,
                                        contour_method, contours, cmap=cmap,
                                        line_contours=lines)
            add_colorbar_ax(ax, cf, field_label, location='bottom', cbar_labelpad=-10)
            # Don't add ylabels unless left-most subplots
            ylabel = True if i % 3 == 0 else None
            ylabelpad = -30 if i > 2 else -10
            tomplot_field_title(ax, title, minmax=True, field_data=field_data)
        # These subplots tend to be quite clustered together, so move them apart a bit
        fig.subplots_adjust(wspace=0.3, hspace=0.3)
        fig.suptitle(f'Baroclinic Wave at {time_in_days} days')
        # ---------------------------------------------------------------------------- #
        # Save figure
        # ---------------------------------------------------------------------------- #
        plot_name = f'{plot_stem}_{time_in_days}_days.png'
        print(f'Saving figure to {plot_name}')
        fig.savefig(plot_name, bbox_inches='tight')
        plt.close()
