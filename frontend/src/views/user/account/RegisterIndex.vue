<script setup>
import {ref} from "vue";
import {useUserStore} from "@/stores/user.js";
import {useRouter} from "vue-router";
import api from "@/js/http/api.js";

const username = ref('')
const password = ref('')
const passwordConfirmed = ref('')
const errorMessage = ref('')

const user = useUserStore()
const router = useRouter()

async function handleRegister() {
  errorMessage.value = ''
  if (!username.value.trim()) {
    errorMessage.value = '用户名不能为空'
  } else if (!password.value.trim()) {
    errorMessage.value = '密码不能为空'
  } else if (password.value.trim() !== passwordConfirmed.value.trim()) {
    errorMessage.value = '两次输入的密码不一致'
  } else {
    try {
      const res = await api.post('/api/user/account/register/', {
        username: username.value,
        password: password.value,
      })
      const data = res.data
      if (data.result === 'success') {
        user.setAccessToken(data.access)
        user.setUserInfo(data)
        await router.push({
          name: 'home-index'
        })
      } else {
        errorMessage.value = data.result
      }
    } catch (err) {

    }
  }
}

</script>

<template>
  <div class="flex justify-center items-center min-h-[80vh] px-4 py-8">
    <div class="glass-card rounded-3xl p-8 w-full max-w-md fade-in">
      <div class="text-center mb-8">
        <h1 class="text-3xl font-bold gradient-text mb-2">创建账号</h1>
        <p class="text-gray-500">加入 AIFriends，开始你的虚拟之旅</p>
      </div>
      <form @submit.prevent="handleRegister" class="space-y-5">
        <div class="space-y-2">
          <label class="label text-sm font-medium text-gray-700">用户名</label>
          <input v-model="username" type="text" class="input w-full input-glow rounded-xl bg-white/70 border-white/30" placeholder="请输入用户名" />
        </div>

        <div class="space-y-2">
          <label class="label text-sm font-medium text-gray-700">密码</label>
          <input v-model="password" type="password" class="input w-full input-glow rounded-xl bg-white/70 border-white/30" placeholder="请输入密码" />
        </div>

        <div class="space-y-2">
          <label class="label text-sm font-medium text-gray-700">确认密码</label>
          <input v-model="passwordConfirmed" type="password" class="input w-full input-glow rounded-xl bg-white/70 border-white/30" placeholder="请再次输入密码" />
        </div>

        <p v-if="errorMessage" class="text-sm text-red-500 bg-red-50 p-3 rounded-lg">{{errorMessage}}</p>

        <button class="btn w-full btn-gradient rounded-xl py-6 text-lg font-medium mt-2">注册</button>
        <div class="text-center">
          <span class="text-gray-500">已有账号？</span>
          <RouterLink :to="{name: 'user-login'}" class="text-[#58cc02] font-medium hover:text-[#46a302] transition-colors ml-1">立即登录</RouterLink>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>

</style>