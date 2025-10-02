"""
A tomplot example, for making side-by-side plots from Gusto vertical slice data.
"""

import matplotlib.pyplot as plt
from netCDF4 import Dataset
import numpy as np
from os.path import abspath, dirname
from tomplot import (set_tomplot_style, tomplot_contours, tomplot_cmap,
                     plot_contoured_field, add_colorbar_ax,
                     tomplot_field_title, extract_gusto_coords,
                     reshape_gusto_data,
                     extract_gusto_vertical_slice,
                     extract_gusto_field, apply_gusto_domain)

test = 'moist_baroclinic_channelcomm0'

# ---------------------------------------------------------------------------- #
# Directory for results and plots
# ---------------------------------------------------------------------------- #
# When copying this example these paths need editing, which will usually involve
# removing the abspath part to set directory paths relative to this file
results_file_name = f'{abspath(dirname(__file__))}/../batch_scripts/results/{test}/field_output.nc'
plot_stem = f'{abspath(dirname(__file__))}/../plots/{test}'

# ---------------------------------------------------------------------------- #
# Things that should be altered based on the plot
# ---------------------------------------------------------------------------- #
# Specify lists for variables that are different between subplots
field_names = ['Temperature']#,'u_x','u_y','u_z','Pressure_Vt']
colour_schemes = ['Blues']#,'Blues','Blues','Blues','Blues']
field_labels = [ r"$T \ / $ K"]#,r"u", r"v", r"w",r"P"]

# field_names = ['Temperature']
# colour_schemes = ['Blues','Blues','Blues','Blues','Blues']
# field_labels = [ r"$T \ / $ K",r"u", r"v", r"w",r"P"]

# Things that are the same for both subplots
time_idxs = [-1]
levels = [2]
contour_method = 'tricontour'
for time_idx in time_idxs:
    for level in levels:
        # ---------------------------------------------------------------------------- #
        # Things that are likely the same for all plots
        # ---------------------------------------------------------------------------- #
        set_tomplot_style()
        data_file = Dataset(results_file_name, 'r')
        #breakpoint()
        # Loop through subplots
        for i, (field_name, field_label, colour_scheme) in \
            enumerate(zip(field_names, field_labels, colour_schemes)):
            fig, ax = plt.subplots(1, 1, figsize=(10, 5), sharey='row')
            # ------------------------------------------------------------------------ #
            # Data extraction
            # ------------------------------------------------------------------------ #
            field_data = extract_gusto_field(data_file, field_name, time_idx=time_idx) #- extract_gusto_field(data_file, field_name, time_idx=0)
            coords_X, coords_Y, coords_Z = extract_gusto_coords(data_file, field_name)
            field_data_new, coords_X, coords_Y, coords_Z = reshape_gusto_data(field_data, coords_X, coords_Y, coords_Z,
                        other_arrays=None)
            print(np.shape(field_data_new))
            print(np.shape(coords_X))
            print(np.shape(coords_Y))
            print(np.shape(coords_Z))
            if (field_name=='Temperature'):
                level_val = level
            else:
                level_val = level
            nlevels = np.shape(coords_X[1])
            print("field_name, nlevels, z:", field_name, nlevels, coords_Z[:, level_val-1])
            field_data = field_data_new[:,level_val-1]
            coords_X = coords_X[:,level_val-1]
            coords_Y = coords_Y[:,level_val-1]
            time = data_file['time'][time_idx]
            # ------------------------------------------------------------------------ #
            # Plot data
            # ------------------------------------------------------------------------ #
            contours = tomplot_contours(field_data)
            # print(contours)
            # if field_name == 'Temperature':
            #     contours = [245., 250., 255., 260., 265., 270., 275., 280., 285., 290., 295., 300.]
            # else:
            contours = tomplot_contours(field_data)
            cmap, lines = tomplot_cmap(contours, colour_scheme)
            cf, _ = plot_contoured_field(ax, coords_X, coords_Y, field_data, contour_method,
                                        contours, cmap=cmap, line_contours=lines)
            add_colorbar_ax(ax, cf, field_label, cbar_labelpad=-15)
            # Stop ylabel being generated for second plot
            ylabel = True if i == 0 else None
            #apply_gusto_domain(ax, data_file, ylabel=ylabel, xlabelpad=-10, ylabelpad=-20)
            tomplot_field_title(ax, f't = {time:.1f}', minmax=True, field_data=field_data)
            ax.set_xlabel('x / m')
            ax.set_ylabel('y / m')
            # ---------------------------------------------------------------------------- #
            # Save figure
            # ---------------------------------------------------------------------------- #
            plot_name_new = plot_stem+".png"
            print(f'Saving figure to {plot_name_new}')
            fig.savefig(plot_name_new, bbox_inches='tight')
            plt.close()



