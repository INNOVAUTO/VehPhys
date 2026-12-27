# Ordered state and input names. Each input is held for one control interval.
LAYOUT = {
    "G02": ("X Y VX VY", "AX AY"),
    "G03": ("X Y psi v", "a r"),
    "G04": ("X Y psi v a r", ""),  # constant turn rate and longitudinal acceleration
    "K01": ("Xr Yr psi vR", "aR delta"),
    "K02": ("Xc Yc psi V", "aC delta"),
    "K03": ("Xr Yr psi vR delta", "aR delta_rate"),
    "K04": ("Xr Yr psi vR aR curvature", "jerk curvature_rate"),
    "K06": ("Xc Yc psi vx df dr", "dvx df_rate dr_rate"),
    "A01": ("Xr Yr psi vR delta gamma", "aR delta_rate"),
    "B04": ("X Y psi", "v_left v_right"),
    "L01": ("s vx", "force grade_angle wind_along"),
    "L02": ("vx omega", "net_torque"),
    "D01": ("vy r", "delta U"),
    "D02": ("ey epsi vy r", "delta U road_curvature"),
    "D03": ("Xc Yc psi vx vy r", "delta fx_front fx_rear"),
    "D04": ("Xc Yc psi V beta r", "delta fx_front fx_rear"),
    "D05": ("Xc Yc psi vx vy r wf wr", "delta Tf Tr"),
    "W01": ("Xc Yc psi vx vy r", "dFL dFR dRL dRR FxFL FxFR FxRL FxRR"),
    "W02": ("Xc Yc psi vx vy r wFL wFR wRL wRR", "dFL dFR dRL dRR TFL TFR TRL TRR"),
    "V01": ("zs zu vs vu", "zr active_force"),
    "V02": ("z pitch zf zr vz pitch_rate vf vr", "road_front road_rear"),
    "V03": ("z roll zl zr vz roll_rate vl vr", "road_left road_right"),
    "V04": (
        "z roll pitch zFL zFR zRL zRR vz p q vFL vFR vRL vRR",
        "roadFL roadFR roadRL roadRR",
    ),
}
