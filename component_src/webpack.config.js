// Builds the SegmentMosaic React/D3 component into the Python package folder.
// React and ReactDOM are provided by Dash at runtime, so they are externals.
const path = require('path');

module.exports = {
    mode: 'production',
    entry: './src/lib/index.js',
    output: {
        path: path.resolve(__dirname, '..', 'segment_mosaic'),
        filename: 'segment_mosaic.min.js',
        library: 'segment_mosaic',
        libraryTarget: 'window',
    },
    externals: {
        react: 'React',
        'react-dom': 'ReactDOM',
    },
    module: {
        rules: [
            {
                test: /\.jsx?$/,
                exclude: /node_modules/,
                use: {
                    loader: 'babel-loader',
                    options: {presets: ['@babel/preset-env', ['@babel/preset-react', {runtime: 'classic'}]]},
                },
            },
        ],
    },
};
