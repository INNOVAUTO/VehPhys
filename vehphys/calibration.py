"""Effective steering calibration for the ReV-StED conditional D01 benchmark."""
import torch


def revsted_command(steering_rad, speed_mps):
    """Return [road-wheel angle, measured speed] for D01 within the replay domain."""
    if (steering_rad.shape!=speed_mps.shape or steering_rad.dtype!=speed_mps.dtype
            or steering_rad.dtype not in (torch.float32, torch.float64)
            or not torch.isfinite(steering_rad).all() or not torch.isfinite(speed_mps).all()
            or (steering_rad.abs()>torch.pi/2).any() or (speed_mps<5).any() or (speed_mps>=25).any()):
        raise ValueError('outside the conditional yaw replay envelope')
    return torch.stack([.06156803396241234*steering_rad-.011747985808653844,speed_mps],-1)
