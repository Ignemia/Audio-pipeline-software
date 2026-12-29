"""Messages and answers of the node contract."""

from src.dsp_core.dsp_base_constants import DspBaseConstants


class AudioNodeConstants:
    """Authoritative result messages of AudioNode and its parameter helpers."""

    RESUME_SEAMLESS: int = -1  # m_resume_after_fault: the sound just goes on, blend nothing

    INPUT_NODE_NAME: str = "Mic Input"  # title of the input node and of its preview
    MSG_BATCH_APPLIED: str = "Parameter batch applied"
    MSG_BYPASS_REFUSED: str = "The filter could not set up its bypass transition"
    MSG_BATCH_FAILED: str = "Batch apply error: {error}"
    MSG_BATCH_NOT_TAKEN: str = "A part of the filter refused the settings; the old ones stay"
    MSG_COPY_FAILED: str = "Filter settings could not be copied"
    MSG_ENABLE_REFUSED: str = "The filter refused to switch on or off"
    MSG_MODE_REFUSED: str = "The filter could not change between Basic and Advanced"
    MSG_RESET_FAILED: str = "Sample rate changed, but the filter could not reset its state"
    MSG_BATCH_VALIDATED: str = "Parameter batch validated"
    MSG_PARAMS_NONE: str = "There are no new settings for the filter"
    MSG_NO_SCHEMA: str = "Parameter '{name}' ({kind}) accepted without a validation schema"
    MSG_PARAMETER_UPDATED: str = "Parameter '{name}' updated"
    MSG_PARAMETER_NOT_TAKEN: str = "A part of the filter refused '{name}'; the old value stays"
    MSG_ROLLBACK_FAILED: str = "A refused change of the settings could not be taken back"
    MSG_SAMPLE_RATE_NOT_TAKEN: str = "Sample rate changed, but a part of the filter refused it"
    MSG_SAMPLE_RATE_OUT_OF_RANGE: str = (
        "The app cannot work with {rate} Hz; possible is "
        f"{DspBaseConstants.MIN_SAMPLE_RATE} to {DspBaseConstants.MAX_SAMPLE_RATE} Hz"
    )
    MSG_SAMPLE_RATE_UPDATED: str = "Sample rate successfully updated"
    MSG_SNAPSHOT_RESTORED: str = "Parameter snapshot restored"
