import pytest

import handshake
from display import FRAMES_PER_MESSAGE, MAX_FRAMES
from handshake import HOST_WIDTH, SCENE_FRAMES, WIDTH, Scene

SERVER_LEFT = WIDTH - HOST_WIDTH
STEPS = range(SCENE_FRAMES)


def wire(frame):
    """What a frame shows of a packet: all that is between the hosts and below the label."""
    return {(x, y) for x, y in frame if HOST_WIDTH <= x < SERVER_LEFT and y >= handshake.PACKET_TOP}


def columns(pixels):
    return [x for x, _ in pixels]


def flight(scene):
    return [handshake.packet_pixels(scene, step) for step in STEPS]


def scenes_of(frames):
    return [frames[i:i + SCENE_FRAMES] for i in range(0, len(frames), SCENE_FRAMES)]


def test_fills_whole_messages_and_fits_the_badge():
    count = len(handshake.frames())
    assert count == len(handshake.SCENES) * SCENE_FRAMES
    assert count % FRAMES_PER_MESSAGE == 0
    assert 0 < count <= MAX_FRAMES


def test_stays_on_the_display():
    assert all(0 <= x < WIDTH and 0 <= y < handshake.HEIGHT for frame in handshake.frames() for x, y in frame)


def test_is_the_same_on_every_run():
    assert handshake.frames() == handshake.frames()


def test_hosts_are_visible_in_every_frame_and_nothing_else_is_drawn_over_them():
    hosts = handshake.host_pixels()
    for frame in handshake.frames():
        assert {(x, y) for x, y in frame if not HOST_WIDTH <= x < SERVER_LEFT} == hosts


def test_hosts_stand_at_both_edges_and_look_different():
    hosts = handshake.host_pixels()
    client = {(x, y) for x, y in hosts if x < HOST_WIDTH}
    server = {(x - SERVER_LEFT, y) for x, y in hosts if x >= SERVER_LEFT}
    assert min(columns(hosts)) == 0 and max(columns(hosts)) == WIDTH - 1
    assert client and server and client != server


def test_connection_is_opened_with_a_three_way_handshake():
    assert [(scene.label, scene.to_server) for scene in handshake.SCENES[:3]] == [
        ("SYN", True), ("SYN+ACK", False), ("ACK", True)]
    assert not any(scene.lost for scene in handshake.SCENES[:3])


def test_data_is_lost_once_then_sent_again_and_acknowledged():
    lost, timeout, again, ack = handshake.SCENES[3:7]
    assert lost.lost and lost.to_server
    assert timeout.packet is None
    assert (again.label, again.packet, again.to_server, again.lost) == (lost.label, lost.packet, True, False)
    assert (ack.label, ack.to_server, ack.lost) == ("ACK", False, False)


def test_loop_starts_without_a_connection():
    assert handshake.SCENES[-1].label == "RST"
    assert handshake.SCENES[0].label == "SYN"


def test_frames_show_the_packets_flying_in_the_direction_of_their_scene():
    for scene, shown in zip(handshake.SCENES, scenes_of(handshake.frames())):
        packets = [wire(frame) for frame in shown]
        if scene.packet is None:
            assert not any(packets)
            continue
        if scene.lost:
            packets = packets[:handshake.DROP_STEP + 1]
        assert all(packets)
        fronts = [max(columns(packet)) if scene.to_server else -min(columns(packet)) for packet in packets]
        assert fronts == sorted(set(fronts))


def test_packet_starts_next_to_its_sender_and_ends_at_its_receiver():
    for scene in handshake.SCENES:
        if scene.packet is None or scene.lost:
            continue
        first, *_, last = flight(scene)
        if scene.to_server:
            assert min(columns(first)) == HOST_WIDTH + 1 and max(columns(last)) == SERVER_LEFT - 1
        else:
            assert max(columns(first)) == SERVER_LEFT - 2 and min(columns(last)) == HOST_WIDTH


def test_packet_on_its_way_back_is_the_mirror_of_one_on_its_way_out():
    for step in STEPS:
        out = handshake.packet_pixels(Scene("ACK"), step)
        back = handshake.packet_pixels(Scene("ACK", to_server=False), step)
        assert back == {(WIDTH - 1 - x, y) for x, y in out}


def test_packets_of_different_kinds_look_different():
    shapes = [frozenset(handshake.packet_pixels(Scene("ACK", packet), 3)) for packet in handshake.PACKETS]
    assert len(set(shapes)) == len(handshake.PACKETS) == 3


def test_lost_packet_never_reaches_the_server():
    lost = next(scene for scene in handshake.SCENES if scene.lost)
    packets = flight(lost)
    width = len(handshake.PACKETS[lost.packet][0])
    assert max(x for packet in packets for x in columns(packet)) < SERVER_LEFT - width
    assert packets[-1] == set()


def test_lost_packet_falls_off_the_display():
    lost = next(scene for scene in handshake.SCENES if scene.lost)
    packets = flight(lost)
    tops = [min(y for _, y in packet) for packet in packets if packet]
    flying, falling = tops[:handshake.DROP_STEP + 1], tops[handshake.DROP_STEP:]
    assert set(flying) == {handshake.PACKET_TOP}
    assert falling == sorted(set(falling)) and len(falling) > 2
    sizes = [len(packet) for packet in packets[handshake.DROP_STEP:]]
    assert sizes == sorted(sizes, reverse=True)


def test_retransmit_follows_the_same_path_until_the_drop():
    lost, again = handshake.SCENES[3], handshake.SCENES[5]
    for step in range(handshake.DROP_STEP + 1):
        assert handshake.packet_pixels(lost, step) == handshake.packet_pixels(again, step)


def test_labels_fit_between_the_hosts_and_above_the_packets():
    for scene, label, _ in handshake.walk():
        assert label
        assert HOST_WIDTH < min(columns(label)) and max(columns(label)) < SERVER_LEFT - 1
        assert max(y for _, y in label) < handshake.PACKET_TOP - 1
        assert handshake.text_width(scene.label) <= SERVER_LEFT - HOST_WIDTH - 2


def test_label_is_centered():
    pixels = handshake.label_pixels("SYN+ACK", 0)
    assert abs(min(columns(pixels)) - (WIDTH - 1 - max(columns(pixels)))) <= 1


def test_label_without_dots_stays_the_same():
    assert len({frozenset(handshake.label_pixels("SYN", step)) for step in STEPS}) == 1


def test_dots_of_a_label_show_up_one_after_the_other():
    labels = [handshake.label_pixels("RTO...", step) for step in STEPS]
    assert labels[0] == handshake.text_pixels("RTO", min(columns(labels[0])))
    assert all(a <= b for a, b in zip(labels, labels[1:]))
    assert len({len(label) for label in labels}) == 4
    assert labels[-1] == handshake.text_pixels("RTO...", min(columns(labels[0])))


def test_text_is_placed_by_its_left_edge_and_is_as_wide_as_announced():
    for text in ("SYN", "SYN+ACK", "RTO..."):
        xs = columns(handshake.text_pixels(text, 5))
        assert min(xs) == 5 and max(xs) == 5 + handshake.text_width(text) - 1


def test_all_letters_of_the_font_have_the_same_height_and_straight_edges():
    for rows in handshake.FONT.values():
        assert len(rows) == 5 and len({len(row) for row in rows}) == 1


def test_text_with_unknown_letter_is_rejected():
    with pytest.raises(KeyError):
        handshake.text_pixels("FIN", 0)
    with pytest.raises(KeyError):
        handshake.text_width("syn")


def test_unknown_packet_is_rejected():
    with pytest.raises(KeyError):
        handshake.packet_pixels(Scene("SYN", "parcel"), 0)


@pytest.mark.parametrize("step", [-1, SCENE_FRAMES, 0.5, None])
def test_step_outside_of_a_scene_is_rejected(step):
    with pytest.raises(ValueError):
        handshake.packet_pixels(Scene("SYN"), step)
    with pytest.raises(ValueError):
        handshake.packet_pixels(Scene("RTO...", None), step)
    with pytest.raises(ValueError):
        handshake.label_pixels("SYN", step)
