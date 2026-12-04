        it("classroom: reports the most recently emitted chunk across pause, resume, and stop", async () => {
            mocked(voiceBroadcastRecorder.stop).mockResolvedValue(undefined);
            await voiceBroadcastRecording.start();
            const sequences: number[] = [];
            const sendOne = async (): Promise<void> => {
                const sent = new Promise<void>((resolve) => {
                    mocked(client.sendMessage).mockImplementationOnce(async (_room, content) => {
                        sequences.push(content["io.element.voice_broadcast_chunk"].sequence);
                        resolve();
                        return { event_id: "$classroom" };
                    });
                });
                voiceBroadcastRecorder.emit(VoiceBroadcastRecorderEvent.ChunkRecorded, {
                    buffer: new Uint8Array([1, 2, 3]), length: 1,
                });
                await sent;
            };
            await voiceBroadcastRecording.pause();
            await voiceBroadcastRecording.resume();
            await sendOne();
            await voiceBroadcastRecording.pause();
            await voiceBroadcastRecording.resume();
            await sendOne();
            await voiceBroadcastRecording.stop();
            const states = mocked(client.sendStateEvent).mock.calls.map(([, , content]) =>
                [content.state, content.last_chunk_sequence]);
            expect(sequences).toEqual([1, 2]);
            expect(states).toEqual([["paused", 0], ["resumed", 0], ["paused", 1], ["resumed", 1], ["stopped", 2]]);
        });
