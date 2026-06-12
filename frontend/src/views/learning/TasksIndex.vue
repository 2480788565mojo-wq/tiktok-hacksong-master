<script setup>
import { onMounted, ref } from 'vue'
import api from '@/js/http/api.js'

const plans = ref([])
const loading = ref(true)

const CATEGORY_LABEL = { daily: '每日', stage: '阶段', priority: '重点' }
const CATEGORY_DOT = { daily: 'bg-green-500', stage: 'bg-blue-500', priority: 'bg-red-500' }

onMounted(async () => {
  try {
    const res = await api.get('/api/learning/get_plans/')
    if (res.data.result === 'success') {
      plans.value = res.data.plans
    }
  } catch (err) {
    // silent
  } finally {
    loading.value = false
  }
})

async function toggleTask(task) {
  const newVal = !task.is_completed
  try {
    await api.post('/api/learning/update_task/', {
      task_id: task.id,
      is_completed: newVal,
    })
    task.is_completed = newVal
  } catch (err) {
    // silent
  }
}
</script>

<template>
  <div class="flex justify-center py-2 md:py-4">
    <div class="glass-card w-full max-w-2xl rounded-3xl fade-in">
      <div class="card-body p-8 space-y-6">
        <div>
          <h1 class="text-2xl font-bold gradient-text mb-2">我的任务</h1>
          <p class="text-gray-500">所有学习计划的任务进度一览</p>
        </div>

        <div v-if="loading" class="text-center text-gray-400 py-8">加载中...</div>

        <div v-else-if="plans.length === 0" class="text-center text-gray-400 py-12">
          <p class="mb-2">暂无学习任务</p>
          <p class="text-xs">去首页粘贴抖音链接，自动生成专属学习计划和任务</p>
        </div>

        <div v-else class="space-y-6">
          <div v-for="plan in plans" :key="plan.id" class="bg-white/70 rounded-[var(--radius-lg)] p-5 space-y-3 border border-[#e5f4d9]">
            <div class="flex items-center justify-between">
              <h3 class="font-semibold text-gray-800 truncate flex-1 mr-3">{{ plan.title }}</h3>
              <span class="text-xs text-gray-400 shrink-0">{{ plan.completed_count }}/{{ plan.task_count }}</span>
            </div>

            <div class="space-y-1">
              <div v-for="task in plan.tasks" :key="task.id"
                   class="capsule-item flex items-center gap-3 py-2 px-3 mb-2 transition-colors cursor-pointer"
                   @click="toggleTask(task)">
                <input type="checkbox" class="checkbox checkbox-sm"
                       :checked="task.is_completed"
                       @click.stop />
                <span class="w-1.5 h-1.5 rounded-full shrink-0" :class="CATEGORY_DOT[task.category]"></span>
                <span class="text-sm flex-1" :class="{ 'line-through text-gray-400': task.is_completed, 'text-gray-700': !task.is_completed }">
                  {{ task.title }}
                </span>
                <span class="text-xs text-gray-400 shrink-0">{{ CATEGORY_LABEL[task.category] }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
