<template>
  <el-container class="layout">
    <el-aside width="200px" class="sidebar">
      <div class="logo">公众号助手</div>
      <el-menu :default-active="'/history'" router>
        <el-menu-item index="/articles">
          <el-icon><Document /></el-icon>文章列表
        </el-menu-item>
        <el-menu-item index="/history">
          <el-icon><Clock /></el-icon>发布历史
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-main>
      <el-card>
        <template #header>发布历史</template>
        <el-empty description="发布历史功能待实现" />
      </el-card>
    </el-main>
  </el-container>
</template>

<script setup></script>

<style scoped>
.layout { height: 100vh; }
.sidebar { background: #304156; }
.logo { color: #fff; font-size: 16px; font-weight: bold; padding: 20px; text-align: center; }
</style>
