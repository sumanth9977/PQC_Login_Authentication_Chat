// frontend/config-overrides.js
const webpack = require('webpack');

module.exports = function override(config) {
  const fallback = config.resolve.fallback || {};
  Object.assign(fallback, {
    "crypto": require.resolve("crypto-browserify"),
    "stream": require.resolve("stream-browserify"),
    "assert": require.resolve("assert"),
    "http": require.resolve("stream-http"),
    "https": require.resolve("https-browserify"),
    "os": require.resolve("os-browserify/browser"),
    "url": require.resolve("url"),
    "vm": require.resolve("vm-browserify"),
    "process": require.resolve("process/browser"),
    "buffer": require.resolve("buffer")
  });
  config.resolve.fallback = fallback;

  // Enhanced plugins configuration
  config.plugins = (config.plugins || []).concat([
    new webpack.ProvidePlugin({
      process: 'process/browser.js',  // Fixed: Add .js extension
      Buffer: ['buffer', 'Buffer']
    }),
    new webpack.DefinePlugin({
      'process.env': JSON.stringify(process.env)
    })
  ]);

  // Ensure webpack resolves .mjs files properly
  config.resolve.extensions = [...(config.resolve.extensions || []), '.mjs', '.js', '.jsx', '.ts', '.tsx'];

  // Handle .mjs files
  config.module.rules.push({
    test: /\.mjs$/,
    include: /node_modules/,
    type: 'javascript/auto'
  });

  // Ignore source map warnings
  config.ignoreWarnings = [/Failed to parse source map/];

  // Fix for react-router v7+ compatibility
  config.resolve.alias = {
    ...config.resolve.alias,
    'process/browser': require.resolve('process/browser')
  };

  return config;
};