<script setup>
import {useUserStore} from "@/stores/user.js";
import {ref} from "vue";

const props = defineProps(['message', 'character'])
const user = useUserStore()
const audioRef = ref(null)
const isPlaying = ref(false)
const audioUrl = ref(null)

function base64ToBlob(base64) {
  const byteString = atob(base64)
  const mimeString = 'audio/mpeg'
  const ab = new ArrayBuffer(byteString.length)
  const ia = new Uint8Array(ab)
  for (let i = 0; i < byteString.length; i++) {
    ia[i] = byteString.charCodeAt(i)
  }
  return new Blob([ab], { type: mimeString })
}

function playAudio() {
  console.log('播放音频，chunk 数量:', props.message.audioChunks?.length)
  if (!props.message.audioChunks || props.message.audioChunks.length === 0) {
    console.log('没有音频数据')
    return
  }

  const blobs = props.message.audioChunks.map(chunk => base64ToBlob(chunk))
  const combinedBlob = new Blob(blobs, { type: 'audio/mpeg' })
  console.log('合并后的 blob 大小:', combinedBlob.size, '字节')

  if (audioUrl.value) {
    URL.revokeObjectURL(audioUrl.value)
  }

  audioUrl.value = URL.createObjectURL(combinedBlob)
  console.log('创建音频 URL:', audioUrl.value)

  if (audioRef.value) {
    audioRef.value.src = audioUrl.value
    audioRef.value.currentTime = 0
    audioRef.value.play()
    isPlaying.value = true
  }
}

function handlePlay() {
  isPlaying.value = true
}

function handlePause() {
  isPlaying.value = false
}

function handleEnded() {
  isPlaying.value = false
}
</script>

<template>
  <div v-if="message.content" class="fade-in">
    <div v-if="message.role === 'ai'" class="chat chat-start">
      <div class="chat-image">
        <div class="w-12 rounded-full overflow-hidden">
          <img :src="character.photo" alt="" class="w-full h-full object-cover">
        </div>
      </div>
      <div class="chat-bubble bg-gradient-to-br from-purple-50 to-blue-50 text-gray-800 border border-purple-100 shadow-lg whitespace-pre-wrap break-all rounded-2xl">
        <div v-if="message.thinking" class="flex items-center gap-2 text-purple-400 italic">
          <span>{{ message.content }}</span>
          <span class="flex gap-1 mt-1">
            <span class="w-1.5 h-1.5 bg-purple-400 rounded-full animate-bounce" style="animation-delay:0ms"></span>
            <span class="w-1.5 h-1.5 bg-purple-400 rounded-full animate-bounce" style="animation-delay:150ms"></span>
            <span class="w-1.5 h-1.5 bg-purple-400 rounded-full animate-bounce" style="animation-delay:300ms"></span>
          </span>
        </div>
        <div v-else>{{ message.content }}</div>
        <div v-if="message.audioChunks && message.audioChunks.length > 0" class="mt-3">
          <button
            @click="playAudio"
            class="btn btn-sm bg-gradient-to-r from-purple-500 to-blue-500 text-white border-none hover:from-purple-600 hover:to-blue-600 transition-all duration-300 rounded-full px-4"
          >
            <span v-if="isPlaying">🔊 播放中</span>
            <span v-else>🔊 播放语音</span>
          </button>
        </div>
      </div>
    </div>
    <div v-else class="chat chat-end">
      <div class="chat-image">
        <div class="w-12 rounded-full overflow-hidden">
          <img :src="user.photo" alt="" class="w-full h-full object-cover">
        </div>
      </div>
      <div class="chat-bubble bg-gradient-to-br from-blue-500 to-purple-600 text-white shadow-lg whitespace-pre-wrap break-all rounded-2xl">{{ message.content }}</div>
    </div>
    <audio
      ref="audioRef"
      @play="handlePlay"
      @pause="handlePause"
      @ended="handleEnded"
      style="display: none;"
    />
  </div>
</template>

<style scoped>

</style>
