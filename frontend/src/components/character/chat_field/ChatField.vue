<script setup>
import {computed, nextTick, ref, useTemplateRef} from "vue";
import InputField from "@/components/character/chat_field/input_field/InputField.vue";
import CharacterPhotoField from "@/components/character/chat_field/character_photo_field/CharacterPhotoField.vue";
import ChatHistory from "@/components/character/chat_field/chat_history/ChatHistory.vue";

const props = defineProps(['friend'])
const modalRef = useTemplateRef('modal-ref')
const inputRef = useTemplateRef('input-ref')
const chatHistoryRef = useTemplateRef('chat-history-ref')
const history = ref([])


async function showModal() {
  history.value = []
  modalRef.value.showModal()

  await nextTick()
  inputRef.value.focus()
}


const modalStyle = computed(() => {
  if (props.friend) {
    return {
      backgroundImage: `url(${props.friend.character.background_image})`,
      backgroundSize: 'cover',
      backgroundPosition: 'center',
      backgroundRepeat: 'no-repeat',
    }
  } else {
    return {}
  }
})
function handlePushBackMessage(msg) {
  history.value.push(msg)
  chatHistoryRef.value.scrollToBottom()
}

function handleAddToLastMessage(delta) {
  history.value.at(-1).content += delta
  chatHistoryRef.value.scrollToBottom()
}

function handleAddAudioToLastMessage(audioChunk) {
  history.value.at(-1).audioChunks.push(audioChunk)
}

function handleSetLastMessage(text) {
  history.value.at(-1).content = text
  history.value.at(-1).thinking = true
  chatHistoryRef.value.scrollToBottom()
}

function handleClearLastMessage() {
  history.value.at(-1).content = ''
  history.value.at(-1).thinking = false
}

function handlePushFrontMessage(msg) {
  history.value.unshift(msg)
}

function handleClose() {
  modalRef.value.close()
  inputRef.value.close()
}


defineExpose({
  showModal,
})
</script>

<template>
  <dialog ref="modal-ref" class="modal modal-bottom sm:modal-middle">
    <div class="modal-box w-screen h-screen max-w-none max-h-none rounded-none p-0 overflow-hidden" :style="modalStyle">
      <div class="relative flex h-full w-full flex-col bg-black/20 backdrop-blur-sm">
        <button @click="handleClose" class="btn btn-circle absolute right-4 top-4 z-20 bg-black/40 text-white hover:bg-black/60 border-0 text-lg font-bold w-10 h-10 min-h-0">✕</button>

        <div class="relative flex-1 min-h-0">
          <ChatHistory
              ref="chat-history-ref"
              v-if="friend"
              :history="history"
              :friendId="friend.id"
              :character="friend.character"
              @pushFrontMessage="handlePushFrontMessage"
          />

          <CharacterPhotoField v-if="friend" :character="friend.character" />
        </div>

        <div class="relative z-10 px-3 pb-4 pt-2">
          <InputField
              v-if="friend"
              ref="input-ref"
              :friendId="friend.id"
              @pushBackMessage="handlePushBackMessage"
              @addToLastMessage="handleAddToLastMessage"
              @addAudioToLastMessage="handleAddAudioToLastMessage"
              @setLastMessage="handleSetLastMessage"
              @clearLastMessage="handleClearLastMessage"
          />
        </div>
      </div>
    </div>
  </dialog>
</template>

<style scoped>

</style>
