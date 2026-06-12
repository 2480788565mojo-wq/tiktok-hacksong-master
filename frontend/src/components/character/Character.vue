<script setup>
import {ref, useTemplateRef} from "vue";
import {useUserStore} from "@/stores/user.js";
import UpdateIcon from "@/components/character/icons/UpdateIcon.vue";
import RemoveIcon from "@/components/character/icons/RemoveIcon.vue";
import DuoMascotSticker from "@/components/ui/DuoMascotSticker.vue";
import api from "@/js/http/api.js";
import ChatField from "@/components/character/chat_field/ChatField.vue";
import {useRouter} from "vue-router";

const props = defineProps(['character', 'canEdit', 'canRemoveFriend', 'friendId'])
const emit = defineEmits(['remove'])
const isHover = ref(false)
const user = useUserStore()
const router = useRouter()


async function handleRemoveCharacter() {
  try {
    const res = await api.post('/api/create/character/remove/', {
      character_id: props.character.id,
    })
    if (res.data.result === 'success') {
      emit('remove', props.character.id)
    }
  } catch (err) {
  }
}
async function handleRemoveFriend() {
  try {
    const res = await api.post('/api/friend/remove/', {
      friend_id: props.friendId,
    })
    if (res.data.result === 'success') {
      emit('remove', props.friendId)
    }
  } catch (err) {
  }
}

const chatFieldRef = useTemplateRef('chat-field-ref')
const friend = ref(null)

async function openChatField() {
  if (!user.isLogin()) {
    await router.push({
      name: 'user-login'
    })
  } else {
    try {
      const res = await api.post('/api/friend/get_or_create/', {
        character_id: props.character.id,
      })
      const data = res.data
      if (data.result === 'success') {
        friend.value = data.friend
        chatFieldRef.value.showModal()
      }
    } catch (err) {
      console.log(err)
    }
  }
}

</script>

<template>
  <div class="hover-lift card-hover">
    <div class="avatar cursor-pointer" @mouseover="isHover=true" @mouseout="isHover=false" @click="openChatField">
      <div class="w-60 h-100 rounded-3xl relative overflow-hidden shadow-2xl">
        <img :src="character.background_image" class="transition-all duration-500" :class="{'scale-110': isHover}" alt="">
        <div class="absolute inset-0 bg-gradient-to-t from-black/70 via-black/20 to-transparent"></div>

        <div v-if="canEdit && character.author.user_id === user.id" class="absolute right-2 top-2 flex gap-2" :class="{'opacity-100': isHover, 'opacity-0': !isHover}">
          <RouterLink @click.stop :to="{name: 'update-character', params: {character_id: character.id}}" class="btn btn-circle btn-sm bg-white/20 backdrop-blur-md hover:bg-white/40 text-white border-none transition-all duration-300">
            <UpdateIcon />
          </RouterLink>
          <button @click.stop="handleRemoveCharacter" class="btn btn-circle btn-sm bg-white/20 backdrop-blur-md hover:bg-red-500/40 text-white border-none transition-all duration-300">
            <RemoveIcon />
          </button>
        </div>

        <div class="absolute left-3 top-3 z-20 w-24 h-20 rounded-[28px] bg-white/95 backdrop-blur-sm border border-white/80 shadow-[0_10px_30px_rgba(88,204,2,0.18)] p-1.5 transition-all duration-300" :class="{'scale-105 rotate-0': isHover, 'scale-100 rotate-[-6deg]': !isHover}">
          <DuoMascotSticker />
        </div>

        <div v-if="canRemoveFriend" class="absolute right-2 top-2" :class="{'opacity-100': isHover, 'opacity-0': !isHover}">
          <button @click.stop="handleRemoveFriend" class="btn btn-circle btn-sm bg-white/20 backdrop-blur-md hover:bg-red-500/40 text-white border-none transition-all duration-300">
            <RemoveIcon />
          </button>
        </div>

        <div class="absolute left-4 bottom-20 transition-all duration-300" :class="{'scale-110': isHover}">
          <div class="w-20 rounded-full shadow-lg overflow-hidden">
            <img :src="character.photo" alt="" class="w-full h-full object-cover">
          </div>
        </div>
        <div class="absolute left-28 right-4 bottom-24 text-white font-bold text-xl line-clamp-1 break-all drop-shadow-lg transition-all duration-300" :class="{'translate-x-1': isHover}">
          {{ character.name }}
        </div>
        <div class="absolute left-4 right-4 bottom-4 text-white/90 text-sm line-clamp-3 break-all drop-shadow transition-all duration-300" :class="{'translate-y-[-4px]': isHover}">
          {{ character.profile }}
        </div>
      </div>
    </div>
    <RouterLink :to="{name: 'user-space-index', params: {user_id: character.author.user_id}}" class="flex items-center mt-4 gap-3 w-60 px-2 py-2 rounded-xl hover:bg-white/50 transition-all duration-300">
      <div class="w-8 rounded-full overflow-hidden">
        <img :src="character.author.photo" alt="" class="w-full h-full object-cover">
      </div>
      <div class="text-sm text-gray-600 font-medium line-clamp-1 break-all">{{ character.author.username }}</div>
    </RouterLink>
    <ChatField ref="chat-field-ref" :friend="friend" />
  </div>
</template>

<style scoped>

</style>
