window.onload = function() {
    console.assert(urlCookieConsent, "AssertionError: 'urlCookieConsent' is not declared");
    console.assert(urlPrivacy, "AssertionError: 'urlPrivacy' is not declared");

    // Check if the excluded URL is present
    if (window.location.pathname === urlPrivacy ) {
        // Do nothing if the URL matches the excluded URL
        return;

    } else {
        // Check if the cookie consent cookie exists
        if (!Cookies.get('cookieConsent')) {
          // Make an AJAX request to the cookie consent view
          const xhr = new XMLHttpRequest();
          xhr.open('GET', urlCookieConsent);
          xhr.onload = function() {
              // Get the modal element from the HTML
              const modalPlaceholder = document.querySelector('#modal-placeholder');

              // Add the modal HTML to the modal element
              modalPlaceholder.innerHTML = xhr.response;

              // Create modal and prevent closing it with keyboard or click outside
              const modal = new bootstrap.Modal(document.getElementById('modal'), {backdrop: 'static', keyboard: false});
              modal.show();

              // Get the checkbox elements inside the modal
              const checkbox1 = modalPlaceholder.querySelector('#necessary');
              const checkbox2 = modalPlaceholder.querySelector('#analytical');
              const checkbox3 = modalPlaceholder.querySelector('#marketing');

              // Get the button that saves the cookie settings
              const allowNecessaryButton = modalPlaceholder.querySelector('#allow-necessairy');
              const allowSelectedButton = modalPlaceholder.querySelector('#allow-selected');
              const allowAllButton = modalPlaceholder.querySelector('#allow-all');

              // Add a click event listener to the button
              allowNecessaryButton.addEventListener('click', () => {
                // Create an object with the checkbox values
                const cookieSettings = {
                  necessary: true,
                }
                // Set the cookie consent and settings cookies
                setCookieConsent(cookieSettings);
                // Close the modal
                modal.hide();
                });

              // Add a click event listener to the button
              allowSelectedButton.addEventListener('click', () => {
                // Create an object with the checkbox values
                const cookieSettings = {
                  necessary: true,
                  analytical: checkbox2.checked,
                  marketing: checkbox3.checked
                }
                // Set the cookie consent and settings cookies
                setCookieConsent(cookieSettings);
                // Close the modal
                modal.hide();
                });

              // Add a click event listener to the button
              allowAllButton.addEventListener('click', () => {
                // Create an object with the checkbox values
                const cookieSettings = {
                  necessary: true,
                  analytical: checkbox2.checked,
                  marketing: checkbox3.checked
                }
                // Set the cookie consent and settings cookies
                setCookieConsent(cookieSettings);
                // Close the modal
                modal.hide();
                });

            };
            xhr.send();
        } else {
              // Get the cookie settings from the cookie
              const cookieSettings = JSON.parse(Cookies.get('cookieSettings'));

              // Apply the cookie settings
              const checkbox1 = document.querySelector('#necessary');
              if (checkbox1) checkbox1.checked = !!cookieSettings.necessary;

              const checkbox2 = document.querySelector('#analytical');
              if (checkbox2) checkbox2.checked = !!cookieSettings.analytical;

              const checkbox3 = document.querySelector('#marketing');
              if (checkbox3) checkbox3.checked = !!cookieSettings.marketing;
         }
    }
};

function setCookieConsent(cookieSettings) {
    // Save the cookie settings to a cookie
    Cookies.set('cookieSettings', JSON.stringify(cookieSettings), { expires: 365, sameSite: 'lax' });

    // Set the cookie consent cookie to true
    Cookies.set('cookieConsent', 'true', { expires: 365, sameSite: 'lax' });
}