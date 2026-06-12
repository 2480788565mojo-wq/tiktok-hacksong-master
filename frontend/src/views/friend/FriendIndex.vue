<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, useTemplateRef } from "vue";
import api from "@/js/http/api.js";
import ChatField from "@/components/character/chat_field/ChatField.vue";

const friends = ref([])
const isLoading = ref(false)
const hasFriends = ref(true)
const sentinelRef = useTemplateRef('sentinel-ref')
const chatFieldRef = useTemplateRef('chat-field-ref')
const selectedFriend = ref(null)

function checkSentinelVisible() {
  if (!sentinelRef.value) return false
  const rect = sentinelRef.value.getBoundingClientRect()
  return rect.top < window.innerHeight && rect.bottom > 0
}

async function loadMore() {
  if (isLoading.value || !hasFriends.value) return
  isLoading.value = true

  let newFriends = []
  try {
    const res = await api.get('/api/friend/get_list/', {
      params: { items_count: friends.value.length }
    })
    if (res.data.result === 'success') {
      newFriends = res.data.friends
    }
  } catch (err) {
  } finally {
    isLoading.value = false
    if (newFriends.length === 0) {
      hasFriends.value = false
    } else {
      friends.value.push(...newFriends)
      await nextTick()
      if (checkSentinelVisible()) await loadMore()
    }
  }
}

let observer = null
onMounted(async () => {
  await loadMore()
  observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) loadMore()
    })
  }, { root: null, rootMargin: '2px', threshold: 0 })
  if (sentinelRef.value) observer.observe(sentinelRef.value)
})

function removeFriend(friendId) {
  friends.value = friends.value.filter(f => f.id !== friendId)
}

async function openChat(friend) {
  selectedFriend.value = friend
  await nextTick()
  chatFieldRef.value?.showModal()
}

onBeforeUnmount(() => {
  observer?.disconnect()
})
</script>

<template>
  <div class="flex justify-center py-2 md:py-4">
    <div class="glass-card w-full max-w-2xl rounded-3xl fade-in">
      <div class="card-body p-6 space-y-1">
        <div class="flex items-center justify-between pb-4 border-b border-gray-100">
          <h1 class="text-xl font-bold gradient-text">我的教练</h1>
          <span class="text-sm text-gray-400">{{ friends.length }} 位教练</span>
        </div>

        <div v-if="friends.length === 0 && !isLoading" class="text-center text-gray-400 py-12">
          暂无教练，去首页生成学习计划吧
        </div>

        <div
          v-for="friend in friends"
          :key="friend.id"
          class="capsule-item flex items-center gap-4 px-4 py-3 mb-2 cursor-pointer group"
          @click="openChat(friend)"
        >
          <div class="avatar shrink-0">
            <div class="w-14 h-14 rounded-xl overflow-hidden bg-gray-200">
              <img :src="friend.character.photo" :alt="friend.character.name" class="w-full h-full object-cover" />
            </div>
          </div>

          <div class="flex-1 min-w-0">
            <div class="flex items-center justify-between gap-2">
              <div class="font-semibold text-gray-800 truncate">{{ friend.character.name }}</div>
              <div class="text-xs text-gray-400 shrink-0">{{ friend.update_time }}</div>
            </div>
            <div class="text-sm text-gray-500 truncate mt-0.5">
              {{ friend.last_message }}
            </div>
          </div>

          <button
            class="btn btn-ghost btn-xs text-gray-400 hover:text-red-500 opacity-0 group-hover:opacity-100 transition-opacity"
            @click.stop="removeFriend(friend.id)"
          >
            删除
          </button>
        </div>

        <div ref="sentinel-ref" class="h-2"></div>
        <div v-if="isLoading" class="text-gray-400 text-sm p-4 text-center">加载中...</div>
      </div>
    </div>

    <ChatField ref="chat-field-ref" :friend="selectedFriend" />
  </div>
</template>
