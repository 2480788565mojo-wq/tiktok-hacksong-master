<script setup>
import { nextTick, onMounted, ref, useTemplateRef } from 'vue'
import api from '@/js/http/api.js'
import ChatField from '@/components/character/chat_field/ChatField.vue'
import Photo from '@/views/create/character/components/Photo.vue'
import BackgroundImage from '@/views/create/character/components/BackgroundImage.vue'
import Voice from '@/views/create/character/components/Voice.vue'
import ColorSparkIcon from '@/components/ui/ColorSparkIcon.vue'
import ColorBookmarkIcon from '@/components/ui/ColorBookmarkIcon.vue'
import ColorCheckIcon from '@/components/ui/ColorCheckIcon.vue'
import { base64ToFile } from '@/js/utils/base64_to_file.js'

const url = ref('')
const loading = ref(false)
const errorMessage = ref('')
const currentPlan = ref(null)
const plans = ref([])
const loadingPlans = ref(false)
const chatFieldRef = useTemplateRef('chatFieldRef')
const chatFriend = ref(null)
const togglingTaskIds = ref(new Set())

// 教练定制弹窗
const customizeModal = useTemplateRef('customizeModal')
const coachName = ref('')
const voices = ref([])
const coachPhoto = ref('')
const coachBg = ref('')
const curVoiceId = ref(null)
const savingCoach = ref(false)

const photoRef = useTemplateRef('photoRef')
const bgRef = useTemplateRef('bgRef')
const voiceRef = useTemplateRef('voiceRef')

onMounted(async () => {
  await loadPlans()
  // 预加载音色列表
  try {
    const res = await api.get('/api/create/character/voice/get_list/')
    if (res.data.result === 'success') voices.value = res.data.voices
  } catch (err) { /* silent */ }
})

async function loadPlans() {
  loadingPlans.value = true
  try {
    const res = await api.get('/api/learning/get_plans/')
    if (res.data.result === 'success') plans.value = res.data.plans
  } catch (err) { /* silent */ }
  finally { loadingPlans.value = false }
}

async function handleCreatePlan() {
  errorMessage.value = ''
  currentPlan.value = null

  if (!url.value.trim()) {
    errorMessage.value = '请输入抖音视频链接'
    return
  }

  loading.value = true
  try {
    const res = await api.post('/api/learning/create_plan/', { url: url.value.trim() })
    if (res.data.result === 'success') {
      currentPlan.value = res.data.plan
      chatFriend.value = {
        id: res.data.plan.friend_id,
        character: res.data.plan.coach_character,
      }
      await loadPlans()
    } else {
      errorMessage.value = res.data.detail || '生成失败'
    }
  } catch (err) {
    const detail = err?.response?.data?.detail
    const msg = err?.message
    if (detail) {
      errorMessage.value = `请求失败：${detail}`
    } else if (msg) {
      errorMessage.value = `请求失败：${msg}`
    } else {
      errorMessage.value = '请求失败，请稍后重试'
    }
  } finally {
    loading.value = false
  }
}

async function handleToggleTask(task) {
  if (togglingTaskIds.value.has(task.id)) return
  togglingTaskIds.value.add(task.id)
  const newVal = !task.is_completed
  try {
    const res = await api.post('/api/learning/update_task/', {
      task_id: task.id,
      is_completed: newVal,
    })
    if (res.data.result === 'success') task.is_completed = res.data.task.is_completed
  } catch (err) { /* silent */ }
  finally { togglingTaskIds.value.delete(task.id) }
}

async function openCustomize() {
  if (!chatFriend.value) return

  const char = chatFriend.value.character
  coachName.value = (char?.name || '学习教练').replace('📚 ', '')
  coachPhoto.value = char?.photo || ''
  coachBg.value = char?.background_image || ''
  curVoiceId.value = voices.value[0]?.id || null

  customizeModal.value?.showModal()
}

async function handleStartChat() {
  if (!coachName.value.trim()) return

  savingCoach.value = true
  try {
    const formData = new FormData()
    formData.append('friend_id', chatFriend.value.id)
    formData.append('name', '📚 ' + coachName.value.trim())

    const voiceId = voiceRef.value?.myVoice
    if (voiceId) formData.append('voice_id', voiceId)

    // 头像变了才上传
    const newPhoto = photoRef.value?.myPhoto
    if (newPhoto && newPhoto !== chatFriend.value.character.photo) {
      formData.append('photo', base64ToFile(newPhoto, 'photo.png'))
    }

    // 背景变了才上传
    const newBg = bgRef.value?.myBackgroundImage
    if (newBg && newBg !== chatFriend.value.character.background_image) {
      formData.append('background_image', base64ToFile(newBg, 'background_image.png'))
    }

    const res = await api.post('/api/learning/update_coach/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })

    if (res.data.result === 'success') {
      chatFriend.value.character.name = res.data.coach.name
      chatFriend.value.character.photo = res.data.coach.photo
      chatFriend.value.character.background_image = res.data.coach.background_image

      customizeModal.value?.close()
      await nextTick()
      chatFieldRef.value?.showModal()
    }
  } catch (err) { /* silent */ }
  finally { savingCoach.value = false }
}

async function selectPlan(plan) {
  loading.value = true
  errorMessage.value = ''
  try {
    const res = await api.get('/api/learning/get_plan/', { params: { plan_id: plan.id } })
    if (res.data.result === 'success') {
      currentPlan.value = res.data.plan
      chatFriend.value = {
        id: res.data.plan.friend_id,
        character: res.data.plan.coach_character,
      }
    }
  } catch (err) {
    errorMessage.value = '加载计划详情失败'
  } finally {
    loading.value = false
  }
}

function groupTasks(tasks, category) {
  return (tasks || []).filter(t => t.category === category)
}

const CATEGORY_CONFIG = {
  daily: { label: '每日任务', dot: 'bg-green-500', border: 'border-green-200', bg: 'bg-green-50/60' },
  stage: { label: '阶段性任务', dot: 'bg-blue-500', border: 'border-blue-200', bg: 'bg-blue-50/60' },
  priority: { label: '必学重点', dot: 'bg-red-500', border: 'border-red-200', bg: 'bg-red-50/60' },
}
</script>

<template>
  <div class="flex justify-center py-10 px-4">
    <div class="glass-card w-full max-w-4xl rounded-3xl fade-in">
      <div class="card-body p-8 space-y-6">
        <div class="flex items-start gap-3">
          <div class="mt-1 rounded-2xl bg-[#f2ffe7] p-2 border border-[#dff4cd] shadow-sm">
            <ColorSparkIcon />
          </div>
          <div>
            <h1 class="text-2xl font-bold gradient-text mb-2">学习教练</h1>
            <p class="text-gray-500">粘贴抖音知识类视频链接，自动提炼知识点，生成专属学习计划，与AI学习教练一对一对话。</p>
          </div>
        </div>

        <div class="space-y-3">
          <label class="block text-sm font-medium text-gray-700">抖音链接 / 分享文案</label>
          <textarea
            v-model="url"
            rows="3"
            class="textarea textarea-bordered w-full rounded-xl bg-white/80"
            placeholder="例如 https://v.douyin.com/xxxx/ 或完整分享文案"
          />
        </div>

        <button
          class="btn btn-gradient rounded-xl px-6 py-3 font-medium"
          :disabled="loading"
          @click="handleCreatePlan"
        >
          {{ loading ? '解析中，请耐心等待（约30-60秒）...' : '生成学习计划' }}
        </button>

        <p v-if="errorMessage" class="text-sm text-red-500 bg-red-50 p-4 rounded-xl">{{ errorMessage }}</p>

        <div v-if="currentPlan" class="space-y-6">
          <div class="bg-white/60 rounded-2xl p-5 space-y-4">
            <h2 class="text-lg font-semibold flex items-center gap-2">
              <ColorBookmarkIcon />
              <span>{{ currentPlan.title }}</span>
            </h2>

            <div v-if="currentPlan.knowledge_summary" class="space-y-1">
              <div class="text-sm font-medium text-gray-600">知识总结</div>
              <p class="text-sm text-gray-700 leading-7 whitespace-pre-wrap">{{ currentPlan.knowledge_summary }}</p>
            </div>

            <div v-if="currentPlan.knowledge_framework" class="space-y-1">
              <div class="text-sm font-medium text-gray-600">知识框架</div>
              <pre class="text-sm text-gray-700 leading-6 whitespace-pre-wrap bg-gray-50 p-3 rounded-xl">{{ currentPlan.knowledge_framework }}</pre>
            </div>

            <div v-if="currentPlan.key_difficulties?.length" class="space-y-2">
              <div class="text-sm font-medium text-gray-600">重点难点</div>
              <div v-for="(d, i) in currentPlan.key_difficulties" :key="i"
                   class="flex items-start gap-2 text-sm text-gray-700">
                <span class="text-red-400 font-bold shrink-0">{{ i + 1 }}.</span>
                <span>{{ d }}</span>
              </div>
            </div>
          </div>

          <div class="space-y-4">
            <h3 class="text-base font-semibold text-gray-700 flex items-center gap-2">
              <ColorCheckIcon />
              <span>学习任务清单</span>
              <span class="text-xs text-gray-400 font-normal">
                {{ currentPlan.tasks?.filter(t => t.is_completed).length || 0 }} / {{ currentPlan.tasks?.length || 0 }} 已完成
              </span>
            </h3>

            <div v-for="cfg in ['daily', 'stage', 'priority']" :key="cfg"
                 class="rounded-[var(--radius-lg)] p-4 border" :class="[CATEGORY_CONFIG[cfg].border, CATEGORY_CONFIG[cfg].bg]">
              <div class="flex items-center gap-2 mb-3">
                <ColorSparkIcon v-if="cfg === 'priority'" />
                <ColorCheckIcon v-else-if="cfg === 'daily'" />
                <ColorBookmarkIcon v-else />
                <span class="text-sm font-semibold text-gray-700">{{ CATEGORY_CONFIG[cfg].label }}</span>
              </div>

              <div v-if="groupTasks(currentPlan.tasks, cfg).length === 0" class="text-xs text-gray-400 pl-4">暂无任务</div>

              <div v-for="task in groupTasks(currentPlan.tasks, cfg)" :key="task.id"
                   class="flex items-start gap-3 py-2 pl-2 hover:bg-white/50 rounded-lg transition-colors">
                <input type="checkbox" class="checkbox checkbox-sm mt-0.5"
                       :class="{ 'checkbox-success': cfg === 'daily', 'checkbox-info': cfg === 'stage', 'checkbox-warning': cfg === 'priority' }"
                       :checked="task.is_completed" :disabled="togglingTaskIds.has(task.id)"
                       @change="handleToggleTask(task)" />
                <div class="flex-1 min-w-0">
                  <div class="text-sm font-medium text-gray-800" :class="{ 'line-through text-gray-400': task.is_completed }">
                    {{ task.title }}
                  </div>
                  <div v-if="task.description" class="text-xs text-gray-500 mt-0.5">{{ task.description }}</div>
                </div>
              </div>
            </div>
          </div>

          <div class="flex justify-center pt-2">
            <button class="btn btn-gradient rounded-xl px-8 py-3 font-medium text-base" @click="openCustomize">
              与学习教练对话
            </button>
          </div>
        </div>

        <div v-if="plans.length > 0" class="border-t border-[#e5f4d9] pt-4 space-y-3">
          <h3 class="text-sm font-semibold text-gray-600 flex items-center gap-2">
            <ColorBookmarkIcon />
            <span>历史学习计划</span>
          </h3>
          <div class="space-y-2.5">
            <div v-for="plan in plans" :key="plan.id"
                 class="capsule-item flex items-center justify-between px-4 py-3 cursor-pointer"
                 @click="selectPlan(plan)">
              <div class="flex-1 min-w-0">
                <div class="text-sm font-semibold text-gray-800 truncate">{{ plan.title }}</div>
                <div class="text-xs text-gray-500 mt-1">{{ plan.create_time }} · {{ plan.completed_count }}/{{ plan.task_count }} 已完成</div>
              </div>
              <span class="text-xs text-[#58cc02] shrink-0 ml-3 font-semibold">查看 →</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 教练定制弹窗 -->
    <dialog ref="customizeModal" class="modal modal-middle">
      <div class="modal-box rounded-2xl max-w-sm">
        <h3 class="text-lg font-bold mb-4">定制你的学习教练</h3>

        <Photo ref="photoRef" :photo="coachPhoto" />

        <div class="mt-4">
          <label class="block text-sm text-gray-600 mb-1">教练名字</label>
          <input v-model="coachName" type="text" class="input input-bordered w-full rounded-lg" placeholder="给你的教练起个名字" />
        </div>

        <div class="mt-4">
          <Voice ref="voiceRef" :voices="voices" :curVoiceId="curVoiceId" />
        </div>

        <div class="mt-4">
          <BackgroundImage ref="bgRef" :backgroundImage="coachBg" />
        </div>

        <div class="modal-action">
          <button class="btn btn-ghost btn-sm" @click="customizeModal?.close()">取消</button>
          <button class="btn btn-gradient btn-sm" :disabled="!coachName.trim() || savingCoach" @click="handleStartChat">
            {{ savingCoach ? '保存中...' : '开始对话' }}
          </button>
        </div>
      </div>
    </dialog>

    <ChatField ref="chatFieldRef" :friend="chatFriend" />
  </div>
</template>
