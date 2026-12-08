<template>
  <div class="app">
    <router-view v-slot="{ Component }">
      <template v-if="$route.meta.keepAlive">
        <keep-alive>
          <component :is="Component" />
        </keep-alive>
      </template>
      <template v-else>
        <component :is="Component" />
      </template>
    </router-view>
  </div>
</template>

<script setup>
// App.vue 作为根组件
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen,
    Ubuntu, Cantarell, 'Open Sans', 'Helvetica Neue', sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  font-size: 16px;
  /* 桌面端两侧背景，衬托中间的 App 容器 */
  background-color: #e9edf2;
  color: #333;
  height: 100%;
  width: 100%;
}

.app {
  max-width: 750px;
  margin: 0 auto;
  height: 100%;
  background-color: #fff;
  /* 桌面端：让居中的窄栏看起来是有意为之的 App 容器，而不是没铺满 */
  box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.04), 0 12px 40px rgba(0, 0, 0, 0.10);
}

/* 移动端适配 */
@media screen and (max-width: 750px) {
  html {
    font-size: calc(100vw / 750 * 16);
  }
}

/* 桌面端：把固定定位的头部与底部导航收进 750px 容器，避免横贯整屏 */
@media screen and (min-width: 751px) {
  .van-nav-bar--fixed,
  .van-tabbar--fixed {
    left: 50% !important;
    right: auto !important;
    transform: translateX(-50%) !important;
    width: 750px !important;
    max-width: 100% !important;
  }
}
</style>
