import { MidwayConfig } from '@midwayjs/core';

export default {
  // 本地开发配置
  typeorm: {
    dataSource: {
      default: {
        synchronize: true,
        logging: true,
      },
    },
  },
} as Partial<MidwayConfig>;
