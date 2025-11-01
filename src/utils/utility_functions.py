# region Set device to Apple Metal, CUDA, or CPU in that order
def specify_device():
    """
    Function to specify which device the model should be located on.  Attempt to use Apple Metal as first resort, followed by
    CUDA, before settling on CPU
    :return: device specification
    """
    import torch


    # Use Apple Metal as first resort
    if torch.backends.mps.is_available():
        device = torch.device("mps")
    # Fall back to CUDA if available (for non-Mac systems)
    elif torch.cuda.is_available():
        device = torch.device("cuda")
    # Use CPU as last resort
    else:
        device = torch.device("cpu")

    return device
# endregion