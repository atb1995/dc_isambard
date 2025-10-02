"""
This example uses the compressible Euler equations to solve the hydrostatic
vertical slice gravity wave test case of Skamarock and Klemp, 1994:
``Efficiency and Accuracy of the Klemp-Wilhelmson Time-Splitting Technique'',
MWR.

The domain is larger than the "non-hydrostatic" gravity wave test, so that the
hydrostatic and non-hydrostatic solutions are similar. The domain is one layer
thick in the y-direction, and the Coriolis force is included, which is balanced
by an additional prescribed pressure gradient.

Potential temperature is transported using SUPG, and the degree 1 elements are
used.
"""

from argparse import ArgumentParser, ArgumentDefaultsHelpFormatter
from firedrake import (
    as_vector, SpatialCoordinate, PeriodicRectangleMesh, ExtrudedMesh, exp, sin,
    Function, pi, Ensemble, COMM_WORLD
)
from gusto import (
    Domain, IO, OutputParameters, SemiImplicitQuasiNewton, SSPRK3, DGUpwind,
    TrapeziumRule, SUPGOptions, Perturbation, CompressibleParameters,
    CompressibleEulerEquations, HydrostaticCompressibleEulerEquations,
    CompressibleSolver, compressible_hydrostatic_balance, hydrostatic_parameters,
    Parallel_RIDC, time_derivative, transport, horizontal_transport, vertical_transport,
    implicit, explicit, split_continuity_form, split_hv_advective_form, SplitDGUpwind, Timestepper,
    IMEX_Euler, Parallel_SDC
)

skamarock_klemp_hydrostatic_defaults = {
    'ncolumns': 80,
    'nlayers': 10,
    'dt': 250.0,
    'tmax': 60000.,
    'dumpfreq': 120,
    'dirname': 'skamarock_klemp_hydrostatic',
    'hydrostatic': False
}


def skamarock_klemp_hydrostatic(
        ncolumns=skamarock_klemp_hydrostatic_defaults['ncolumns'],
        nlayers=skamarock_klemp_hydrostatic_defaults['nlayers'],
        dt=skamarock_klemp_hydrostatic_defaults['dt'],
        tmax=skamarock_klemp_hydrostatic_defaults['tmax'],
        dumpfreq=skamarock_klemp_hydrostatic_defaults['dumpfreq'],
        dirname=skamarock_klemp_hydrostatic_defaults['dirname'],
        hydrostatic=skamarock_klemp_hydrostatic_defaults['hydrostatic']
):

    # ------------------------------------------------------------------------ #
    # Test case parameters
    # ------------------------------------------------------------------------ #

    domain_width = 6.0e6               # Width of domain in x direction (m)
    domain_length = 1.0e4              # Length of domain in y direction (m)
    domain_height = 1.0e4              # Height of domain (m)
    Tsurf = 300.                       # Temperature at surface (K)
    wind_initial = 20.                 # Initial wind in x direction (m/s)
    pert_width = 1.0e5                 # Width parameter of perturbation (m)
    deltaTheta = 1.0e-2                # Magnitude of theta perturbation (K)
    N = 0.01                           # Brunt-Vaisala frequency (1/s)
    Omega = 0.5e-4                     # Planetary rotation rate (1/s)
    pressure_gradient_y = -1.0e-4*20   # Prescribed force in y direction (m/s^2)

    # ------------------------------------------------------------------------ #
    # Our settings for this set up
    # ------------------------------------------------------------------------ #

    element_order = 1

    # ------------------------------------------------------------------------ #
    # Set up model objects
    # ------------------------------------------------------------------------ #

    # Domain -- 3D volume mesh
    M = 4
    k = 4
    my_ensemble = Ensemble(COMM_WORLD, COMM_WORLD.size//(M))
    base_mesh = PeriodicRectangleMesh(
        ncolumns, 1, domain_width, domain_length, quadrilateral=True, comm=my_ensemble.comm
    )
    mesh = ExtrudedMesh(base_mesh, nlayers, layer_height=domain_height/nlayers)
    domain = Domain(mesh, dt, "RTCF", element_order)

    # Equation
    parameters = CompressibleParameters(mesh, Omega=Omega)
    balanced_pg = as_vector((0., pressure_gradient_y, 0.))
    if hydrostatic:
        eqns = HydrostaticCompressibleEulerEquations(
            domain, parameters, extra_terms=[("u", balanced_pg)]
        )
    else:
        eqns = CompressibleEulerEquations(
            domain, parameters, extra_terms=[("u", balanced_pg)]
        )

    # I/O
    # Adjust default directory name
    if hydrostatic and dirname == skamarock_klemp_hydrostatic_defaults['dirname']:
        dirname = f'hyd_switch_{dirname}'

    rank_dirname = dirname+"comm"+str(my_ensemble.ensemble_comm.rank)
    output = OutputParameters(
        dirname=rank_dirname, dumpfreq=dumpfreq, dump_vtus=False, dump_nc=True,
        dumplist=['u', 'theta'],
    )
    diagnostic_fields = [Perturbation('theta')]
    io = IO(domain, output, diagnostic_fields=diagnostic_fields)

    # Transport schemes
    eqns = split_continuity_form(eqns)
    eqns = split_hv_advective_form(eqns, "rho")
    eqns = split_hv_advective_form(eqns, "theta")
    eqns.label_terms(lambda t: not any(t.has_label(time_derivative, transport)), implicit)
    eqns.label_terms(lambda t: t.has_label(transport) and t.has_label(horizontal_transport), explicit)
    eqns.label_terms(lambda t: t.has_label(transport) and t.has_label(vertical_transport), implicit)
    eqns.label_terms(lambda t: t.has_label(transport) and not any(t.has_label(horizontal_transport, vertical_transport)), explicit)
    Vt = domain.spaces('theta')

    theta_opts =SUPGOptions(suboptions={"theta":[transport]})
    transport_methods = [
        DGUpwind(eqns, "u"),
        SplitDGUpwind(eqns, "rho"),
        SplitDGUpwind(eqns, "theta", ibp=theta_opts.ibp)
    ]

    nl_solver_parameters = {
        "snes_converged_reason": None,
        "snes_lag_preconditioner_persists":None,
        "snes_lag_preconditioner":-2,
        "snes_lag_jacobian": -2,
        "snes_lag_jacobian_persists": None,
        'snes_ksp_ew': None,
        'snes_ksp_ew_version': 1,
        "snes_ksp_ew_threshold": 1e-2,
        "snes_ksp_ew_rtol0": 1e-3,
        "mat_type": "matfree",
        "ksp_type": "gmres",
        "ksp_converged_reason": None,
        "ksp_atol": 1e-4,
        "ksp_rtol": 1e-4,
        "snes_atol": 1e-4,
        "snes_rtol": 1e-4,
        "ksp_max_it": 400,
        "pc_type": "python",
        "pc_python_type": "firedrake.AssembledPC","assembled": {
            "pc_type": "python",
            "pc_python_type": "firedrake.ASMStarPC",
            "pc_star": {
                "construct_dim": 0,
                "sub_sub": {
                    "pc_type": "lu",
                    "pc_factor_mat_ordering_type": "rcm",
                    "pc_factor_reuse_ordering": None,
                    "pc_factor_reuse_fill": None,
                    "pc_factor_fill": 1.2
                }
            },
        },}

    linear_solver_parameters = {'snes_type': 'ksponly',
                                'ksp_rtol': 1e-5,
                                'ksp_rtol': 1e-7,
                                'ksp_type': 'cg',
                                'pc_type': 'bjacobi',
                                'sub_pc_type': 'ilu'}

     # IMEX time stepper
    base_scheme = IMEX_Euler(domain, options = theta_opts, nonlinear_solver_parameters=nl_solver_parameters, linear_solver_parameters=linear_solver_parameters)
    node_type = "LEGENDRE"
    qdelta_imp = "MIN-SR-FLEX"
    qdelta_exp = "MIN-SR-NS"
    quad_type = "RADAU-RIGHT"

    scheme =Parallel_SDC(base_scheme, domain, M, k, quad_type, node_type, qdelta_imp,
                        qdelta_exp, options = theta_opts,  nonlinear_solver_parameters=nl_solver_parameters,final_update=False,
                        linear_solver_parameters=linear_solver_parameters, initial_guess="copy", communicator=my_ensemble)
    # Time stepper
    stepper = Timestepper(eqns, scheme, io, transport_methods)

    # ------------------------------------------------------------------------ #
    # Initial conditions
    # ------------------------------------------------------------------------ #

    u0 = stepper.fields("u")
    rho0 = stepper.fields("rho")
    theta0 = stepper.fields("theta")

    # spaces
    Vt = domain.spaces("theta")
    Vr = domain.spaces("DG")

    # Thermodynamic constants required for setting initial conditions
    # and reference profiles
    g = parameters.g

    x, _, z = SpatialCoordinate(mesh)

    # N^2 = (g/theta)dtheta/dz => dtheta/dz = theta N^2g => theta=theta_0exp(N^2gz)
    thetab = Tsurf*exp(N**2*z/g)

    theta_b = Function(Vt).interpolate(thetab)
    rho_b = Function(Vr)

    theta_pert = (
        deltaTheta * sin(pi*z/domain_height)
        / (1 + (x - domain_width/2)**2 / pert_width**2)
    )
    theta0.interpolate(theta_b + theta_pert)

    compressible_hydrostatic_balance(eqns, theta_b, rho_b, solve_for_rho=True)

    rho0.assign(rho_b)
    u0.project(as_vector([wind_initial, 0.0, 0.0]))

    stepper.set_reference_profiles([('rho', rho_b),
                                    ('theta', theta_b)])

    # ------------------------------------------------------------------------ #
    # Run
    # ------------------------------------------------------------------------ #

    stepper.run(t=0, tmax=tmax)

# ---------------------------------------------------------------------------- #
# MAIN
# ---------------------------------------------------------------------------- #


if __name__ == "__main__":

    parser = ArgumentParser(
        description=__doc__,
        formatter_class=ArgumentDefaultsHelpFormatter
    )
    parser.add_argument(
        '--ncolumns',
        help="The number of columns in the vertical slice mesh.",
        type=int,
        default=skamarock_klemp_hydrostatic_defaults['ncolumns']
    )
    parser.add_argument(
        '--nlayers',
        help="The number of layers for the mesh.",
        type=int,
        default=skamarock_klemp_hydrostatic_defaults['nlayers']
    )
    parser.add_argument(
        '--dt',
        help="The time step in seconds.",
        type=float,
        default=skamarock_klemp_hydrostatic_defaults['dt']
    )
    parser.add_argument(
        "--tmax",
        help="The end time for the simulation in seconds.",
        type=float,
        default=skamarock_klemp_hydrostatic_defaults['tmax']
    )
    parser.add_argument(
        '--dumpfreq',
        help="The frequency at which to dump field output.",
        type=int,
        default=skamarock_klemp_hydrostatic_defaults['dumpfreq']
    )
    parser.add_argument(
        '--dirname',
        help="The name of the directory to write to.",
        type=str,
        default=skamarock_klemp_hydrostatic_defaults['dirname']
    )
    parser.add_argument(
        '--hydrostatic',
        help=(
            "Whether to use the hydrostatic switch to emulate the "
            + "hydrostatic equations. Otherwise use the full non-hydrostatic"
            + "equations."
        ),
        action="store_true",
        default=skamarock_klemp_hydrostatic_defaults['hydrostatic']
    )
    args, unknown = parser.parse_known_args()

    skamarock_klemp_hydrostatic(**vars(args))
