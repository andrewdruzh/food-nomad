;(function(){
    var myCarouselElement = document.querySelector('#imageCarousel')

    if (myCarouselElement) {
        var carousel = new bootstrap.Carousel(myCarouselElement, {
          interval: 5000,
          touch: false
        })
    }
})()