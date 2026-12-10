"""Writing GDS files: a polygon vertex limit keeps every record below the signed 16-bit length some readers expect."""

import kfactory as kf

MAX_RECORD_BYTES = 0x7FFF  # a GDS record length is a signed 16-bit field in some readers
VERTEX_LIMIT = (
    4000  # vertices per polygon record: 4000 points of 8 bytes stay below the record limit
)


def write_gds(component, path):
    """Write a component with a polygon vertex limit, so no GDS record exceeds the signed 16-bit length."""
    options = kf.save_layout_options()
    options.gds2_max_vertex_count = VERTEX_LIMIT
    return component.write_gds(path, save_options=options)
