import React from "react";
import { MatrixClient, MatrixEvent, Room } from "matrix-js-sdk/src/matrix";
import { SyncState } from "matrix-js-sdk/src/sync";

import Modal from "../src/Modal";
import InfoDialog from "../src/components/views/dialogs/InfoDialog";
import { getClientInformationEventType, pruneClientInformation } from "../src/utils/device/clientInformation";
import { VoiceBroadcastPlaybacksStore, VoiceBroadcastPreRecordingStore, VoiceBroadcastRecordingsStore } from "../src/voice-broadcast";
import { startNewVoiceBroadcastRecording } from "../src/voice-broadcast/utils/startNewVoiceBroadcastRecording";
import { setUpVoiceBroadcastPreRecording } from "../src/voice-broadcast/utils/setUpVoiceBroadcastPreRecording";

function fixture() {
    const remove = jest.fn().mockResolvedValue(undefined);
    const stale = getClientInformationEventType("old.device");
    const types = [getClientInformationEventType("device"), stale, "example.preference.old.device"];
    const accountData = Object.fromEntries(types.map(type => [type, new MatrixEvent({ type, content: {} })]));
    const client = { store: { accountData }, deleteAccountData: remove } as unknown as MatrixClient;
    return { client, remove, stale };
}

it("classroom: keeps every entry until the list of devices is available", async () => {
    const { client, remove } = fixture();
    await pruneClientInformation([], client);
    expect(remove).not.toHaveBeenCalled();
});

it("classroom: removes only the stale full device ID, keeping an unrelated key and a matching suffix", async () => {
    const { client, remove, stale } = fixture();
    await pruneClientInformation(["device"], client);
    expect(remove.mock.calls).toEqual([[stale]]);
});

it.each(["record", "prepare"])("classroom: refuses to %s while disconnected and explains why", async mode => {
    const dialog = jest.spyOn(Modal, "createDialog").mockImplementation(jest.fn());
    try {
        const client = { getSyncState: () => SyncState.Error } as MatrixClient;
        const room = {} as Room;
        const playback = { getCurrent: jest.fn() } as unknown as VoiceBroadcastPlaybacksStore;
        const recording = { getCurrent: jest.fn() } as unknown as VoiceBroadcastRecordingsStore;
        const prepare = { setCurrent: jest.fn() } as unknown as VoiceBroadcastPreRecordingStore;
        const result = mode === "record"
            ? await startNewVoiceBroadcastRecording(room, client, playback, recording)
            : await setUpVoiceBroadcastPreRecording(room, client, playback, recording, prepare);
        expect(result).toBeNull();
        expect(prepare.setCurrent).not.toHaveBeenCalled();
        expect(playback.getCurrent).not.toHaveBeenCalled();
        const options = {
            title: "Connection error",
            description: <p>Unfortunately we're unable to start a recording right now. Please try again later.</p>,
            hasCloseButton: true,
        };
        expect(dialog).toHaveBeenCalledWith(InfoDialog, options);
    } finally {
        dialog.mockRestore();
    }
});
