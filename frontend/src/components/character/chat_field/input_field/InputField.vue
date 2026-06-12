<script setup>
import SendIcon from "@/components/character/icons/SendIcon.vue";
import MicIcon from "@/components/character/icons/MicIcon.vue";
import {onUnmounted, ref, useTemplateRef} from "vue";
import streamApi from "@/js/http/streamApi.js";
import Microphone from "@/components/character/chat_field/input_field/Microphone.vue";

const props = defineProps(['friendId'])
const emit = defineEmits(['pushBackMessage', 'addToLastMessage', 'addAudioToLastMessage'])
const inputRef = useTemplateRef('input-ref')
const message = ref('')
let processId = 0
const showMic = ref(false)

let mediaSource = null;
let sourceBuffer = null;
let audioPlayer = new Audio(); // 全局播放器实例
let audioQueue = [];           // 待写入 Buffer 的二进制队列
let isUpdating = false;        // Buffer 是否正在写入

const initAudioStream = () => {
  audioPlayer.pause();
  audioQueue = [];
  isUpdating = false;

  mediaSource = new MediaSource();
  audioPlayer.src = URL.createObjectURL(mediaSource);

  mediaSource.addEventListener('sourceopen', () => {
    try {
      sourceBuffer = mediaSource.addSourceBuffer('audio/mpeg');
      sourceBuffer.addEventListener('updateend', () => {
        isUpdating = false;
        processQueue();
        if (!audioPlayer.paused) {
          return;
        }
        if (audioQueue.length > 0 || (sourceBuffer.buffered.length > 0 && sourceBuffer.buffered.end(0) - sourceBuffer.buffered.start(0) > 0.1)) {
          audioPlayer.play().catch(() => {});
        }
      });
    } catch (e) {
      console.error("MSE AddSourceBuffer Error:", e);
    }
  });
};

const processQueue = () => {
  if (isUpdating || audioQueue.length === 0 || !sourceBuffer || sourceBuffer.updating) {
    return;
  }

  isUpdating = true;
  const chunk = audioQueue.shift();
  try {
    sourceBuffer.appendBuffer(chunk);
  } catch (e) {
    console.error("SourceBuffer Append Error:", e);
    isUpdating = false;
  }
};

const stopAudio = () => {
  audioPlayer.pause();
  audioQueue = [];
  isUpdating = false;

  if (mediaSource) {
    if (mediaSource.readyState === 'open') {
      try {
        mediaSource.endOfStream();
      } catch (e) {
      }
    }
    mediaSource = null;
  }

  if (audioPlayer.src) {
    URL.revokeObjectURL(audioPlayer.src);
    audioPlayer.src = '';
  }
};

const handleAudioChunk = (base64Data) => {  // 将语音片段添加到播放器队列中
  try {
    const binaryString = atob(base64Data);
    const len = binaryString.length;
    const bytes = new Uint8Array(len);
    for (let i = 0; i < len; i++) {
      bytes[i] = binaryString.charCodeAt(i);
    }

    audioQueue.push(bytes);
    processQueue();
  } catch (e) {
    console.error("Base64 Decode Error:", e);
  }
};

onUnmounted(() => {
  audioPlayer.pause();
  audioPlayer.src = '';
});

function focus() {
  inputRef.value.focus()
}

async function handleSend(event, audio_msg) {
  let content
  if (audio_msg) {
    content = audio_msg.trim()
  } else {
    content = message.value.trim()
  }
  if (!content) return

  initAudioStream()

  const curId = ++ processId
  message.value = ''

  emit('pushBackMessage', {role: 'user', content: content, id: crypto.randomUUID()})
  emit('pushBackMessage', {role: 'ai', content: '', id: crypto.randomUUID(), audioChunks: [], thinking: true})

  let thinkingClear = false
  try {
    await streamApi('/api/friend/message/chat/', {
      body: {
        friend_id: props.friendId,
        message: content,
      },
      onmessage(data, isDone) {
        if (curId !== processId) return

        if (data.thinking) {
          emit('setLastMessage', data.thinking)
        }
        if (data.content) {
          if (!thinkingClear) {
            emit('clearLastMessage')
            thinkingClear = true
          }
          emit('addToLastMessage', data.content)
        }
        if (data.audio) {
          handleAudioChunk(data.audio)
          emit('addAudioToLastMessage', data.audio)
        }
      },
      onerror(err) {
      },
    })
  } catch (err) {
  }
}

function close() {
  ++ processId
  showMic.value = false
  stopAudio()
}

function handleStop() {
  ++ processId
  stopAudio()
}

defineExpose({
  focus,
  close,
})
</script>

<template>
  <form v-if="!showMic" @submit.prevent="handleSend" class="w-full">
    <div class="relative w-full h-14">
      <input
          ref="input-ref"
          v-model="message"
          class="input bg-white/20 backdrop-blur-md text-white text-base w-full h-full rounded-2xl pr-24 border border-white/30 focus:border-white/50 focus:bg-white/25 transition-all duration-300"
          type="text"
          placeholder="输入消息..."
      >
      <div @click="showMic = true" class="absolute right-12 top-1/2 -translate-y-1/2 w-10 h-10 flex justify-center items-center cursor-pointer rounded-full hover:bg-white/20 transition-all duration-300">
        <MicIcon />
      </div>
      <div @click="handleSend" class="absolute right-1 top-1/2 -translate-y-1/2 w-10 h-10 flex justify-center items-center cursor-pointer rounded-full bg-gradient-to-r from-purple-500 to-blue-500 hover:from-purple-600 hover:to-blue-600 transition-all duration-300 shadow-lg">
        <SendIcon />
      </div>
    </div>
  </form>
  <Microphone
      v-else
      @close="showMic = false"
      @send="handleSend"
      @stop="handleStop"
  />
</template>

<style scoped>

</style>
